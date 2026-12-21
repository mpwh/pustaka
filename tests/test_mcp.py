import asyncio
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

from pustaka.core import Wiki, initialize, load

BASE = Path(__file__).resolve().parents[1]

SERVER = ["-m", "pustaka", "serve"]
CARD = dict(
    id="src-hours",
    title="Hours",
    body="Open Saturday.",
    provider="local",
    source_id="hours.md",
    locator="hours.md",
)
PAGE = dict(id="visit", title="Visit", body="Visit Saturday.", sources=["src-hours"])


class Integration(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "team"
        initialize(self.root, "Fictional")
        self.raw = self.root / "raw/hours.md"
        self.raw.write_text("Open Saturday. [unmanaged](other.md)")
        self.wiki = Wiki(self.root)

    def test_isolation_and_conflicts(self):
        other = self.root.parent / "other"
        initialize(other, "Other")
        card = self.wiki.write("ingest", **CARD)
        self.assertFalse(
            self.wiki.write("ingest", **CARD, etag=card["etag"])["changed"]
        )
        self.assertFalse(Wiki(other).query("search", "Saturday")["results"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.wiki.write("ingest", **dict(CARD, id="copy"))
        self.wiki.write("update", **PAGE)
        new = dict(CARD, body="Closed.", etag=card["etag"])
        self.assertEqual(
            self.wiki.write("ingest", **new)["affected"], ["topics/visit.md"]
        )
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.wiki.write("ingest", **new)
        stale = self.wiki.query("read", "visit")
        self.assertIn("status: stale", stale["markdown"])
        self.wiki.write("update", **dict(PAGE, body="Closed.", etag=stale["etag"]))
        self.assertIn("status: current", self.wiki.query("read", "visit")["markdown"])
        for id in ["../other", "index", "bad/page"]:
            with self.assertRaises(ValueError):
                self.wiki.write("update", **dict(PAGE, id=id))
        with self.assertRaises(ValueError):
            self.wiki.write("update", **dict(PAGE, id="invalid", body="[bad](x.md)"))
        self.assertFalse((self.root / "wiki/topics/invalid.md").exists())
        self.assertEqual(self.raw.read_text(), "Open Saturday. [unmanaged](other.md)")
        load(self.root)

    async def test_stdio(self):
        for editor in [False, True]:
            params = StdioServerParameters(
                command=sys.executable,
                args=[*SERVER, "-C", str(self.root)] + (["--editor"] if editor else []),
            )
            async with (
                stdio_client(params) as streams,
                ClientSession(*streams) as client,
            ):
                await client.initialize()
                self.assertEqual(len((await client.list_tools()).tools), 7)
                result = await client.call_tool("wiki_ingest", CARD)
                self.assertEqual(result.isError, not editor, result.content)
                archive = {"id": "src-hours", "reason": "test"}
                if not editor:
                    result = await client.call_tool("wiki_archive", archive)
                    self.assertTrue(result.isError)
                if editor:
                    result = await client.call_tool("wiki_update", PAGE)
                    self.assertFalse(result.isError, result.content)
                    self.assertIn(
                        "Saturday",
                        (
                            await client.call_tool("wiki_read", {"id": "visit"})
                        ).structuredContent["markdown"],
                    )
                    sources = await client.call_tool("wiki_sources", {})
                    self.assertEqual(
                        sources.structuredContent["sources"][0]["used_by"],
                        ["topics/visit.md"],
                    )
        self.assertIn("visit", self.wiki.query("index")["index"])

    async def test_http(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}/mcp"
        reader, editor = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        env = {k: v for k, v in os.environ.items() if not k.startswith("WIKI_")}
        process = subprocess.Popen(
            [
                sys.executable,
                *SERVER,
                "-C",
                str(self.root),
                "--editor",
                "--transport",
                "streamable-http",
                "--port",
                str(port),
            ],
            env=dict(env, WIKI_READER_TOKEN=reader, WIKI_EDITOR_TOKEN=editor),
            stdout=subprocess.DEVNULL,
        )
        try:
            async with httpx.AsyncClient() as http:
                for _ in range(100):
                    try:
                        self.assertEqual((await http.post(url)).status_code, 401)
                        break
                    except httpx.ConnectError:
                        await asyncio.sleep(0.05)
                else:
                    self.fail("no HTTP server")
                self.assertEqual(
                    (
                        await http.post(url, headers={"Authorization": "Bearer wrong"})
                    ).status_code,
                    401,
                )
            for key in [reader, editor]:
                async with httpx.AsyncClient(
                    headers={"Authorization": f"Bearer {key}"}
                ) as http:
                    async with (
                        streamable_http_client(url, http_client=http) as (r, w, _),
                        ClientSession(r, w) as client,
                    ):
                        await client.initialize()
                        self.assertFalse((await client.call_tool("wiki_index")).isError)
                        result = await client.call_tool("wiki_ingest", CARD)
                        self.assertEqual(result.isError, key == reader, result.content)
                        if key == editor:
                            self.assertTrue(
                                (
                                    await client.call_tool(
                                        "wiki_search", {"query": "Saturday"}
                                    )
                                ).structuredContent["results"]
                            )
        finally:
            process.terminate()
            process.wait(timeout=10)

    async def test_introspection(self):
        import time
        from unittest.mock import patch

        from pustaka.server import Verifier

        config = {
            "WIKI_INTROSPECTION": "https://id.example/check",
            "WIKI_ISSUER": "https://id.example",
            "WIKI_RESOURCE": "https://wiki.example/mcp",
            "WIKI_CLIENT_ID": "test",
            "WIKI_CLIENT_SECRET": "fixture",
        }
        with patch.dict(os.environ, config, clear=True):
            verifier = Verifier(8000)
        data = {
            "active": True,
            "iss": verifier.issuer,
            "aud": [verifier.resource],
            "scope": "wiki:read",
            "exp": int(time.time()) + 600,
            "client_id": "test",
        }
        with patch.object(httpx.AsyncClient, "post") as post:
            post.return_value = httpx.Response(200, json=data)
            self.assertEqual(
                (await verifier.verify_token("test")).scopes, ["wiki:read"]
            )
            for change in [
                {"active": False},
                {"exp": 1},
                {"aud": "another"},
                {"iss": "another"},
            ]:
                post.return_value = httpx.Response(200, json={**data, **change})
                self.assertIsNone(await verifier.verify_token("test"))

    def test_examples(self):
        examples = sorted(p for p in (BASE / "examples").iterdir() if p.is_dir())
        self.assertEqual(len(examples), 3)
        for example in examples:
            with self.subTest(example=example.name):
                load(example)
        load(BASE / "tests/fixtures/flat/wiki")

    def test_concurrent_edits(self):
        from concurrent.futures import ThreadPoolExecutor

        tag = self.wiki.write("ingest", **CARD)["etag"]

        def edit(body):
            try:
                Wiki(self.root).write("ingest", **dict(CARD, etag=tag, body=body))
                return "saved"
            except ValueError as exc:
                if "revision conflict" not in str(exc):
                    raise
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(edit, ["A", "B"]), ["saved", "conflict"])
        load(self.root)
