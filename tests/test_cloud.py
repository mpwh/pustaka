import asyncio
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from mcp.server.auth.provider import AuthorizationCode, AuthorizationParams
from mcp.shared.auth import OAuthClientInformationFull

from pustaka.cloud import GitHubLogin, Store, digest

URL = "https://pustaka.example.com"


class CloudAuth(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / "db")
        self.auth = GitHubLogin(self.store, URL, "gh-client", "gh-secret", {"mpwh"})
        self.client = OAuthClientInformationFull(
            client_id="claude",
            redirect_uris=["https://claude.ai/api/mcp/auth_callback"],
        )

    def run_async(self, coroutine):
        return asyncio.run(coroutine)

    def test_store_expiry(self):
        self.store.put("x", "k", {"a": 1}, ttl=-1)
        self.assertIsNone(self.store.get("x", "k"))
        self.store.put("x", "k", {"a": 1})
        self.assertEqual(self.store.get("x", "k"), {"a": 1})

    def test_authorize_sends_user_to_github(self):
        self.run_async(self.auth.register_client(self.client))
        self.assertEqual(
            self.run_async(self.auth.get_client("claude")).client_id, "claude"
        )
        params = AuthorizationParams(
            state="s",
            scopes=None,
            code_challenge="c" * 43,
            redirect_uri="https://claude.ai/api/mcp/auth_callback",
            redirect_uri_provided_explicitly=True,
            resource=f"{URL}/mcp",
        )
        target = urlsplit(self.run_async(self.auth.authorize(self.client, params)))
        query = parse_qs(target.query)
        self.assertEqual(target.netloc, "github.com")
        self.assertEqual(query["redirect_uri"], [f"{URL}/github/callback"])
        self.assertIsNotNone(self.store.get("pending", query["state"][0]))

    def test_tokens_issue_refresh_revoke(self):
        self.store.put("user", "mpwh", {"token": "gh", "id": 1, "name": "M"})
        code = AuthorizationCode(
            code="c",
            scopes=["pustaka"],
            expires_at=9e9,
            client_id="claude",
            code_challenge="c" * 43,
            redirect_uri="https://claude.ai/cb",
            redirect_uri_provided_explicitly=True,
            subject="mpwh",
        )
        self.store.put("code", "c", code.model_dump(mode="json"))
        loaded = self.run_async(self.auth.load_authorization_code(self.client, "c"))
        token = self.run_async(
            self.auth.exchange_authorization_code(self.client, loaded)
        )
        self.assertIsNone(self.store.get("code", "c"))
        self.assertIsNone(self.store.get("access", token.access_token))  # stored hashed
        access = self.run_async(self.auth.load_access_token(token.access_token))
        self.assertEqual((access.subject, access.resource), ("mpwh", f"{URL}/mcp"))
        refresh = self.run_async(
            self.auth.load_refresh_token(self.client, token.refresh_token)
        )
        renewed = self.run_async(
            self.auth.exchange_refresh_token(self.client, refresh, [])
        )
        self.assertIsNone(self.store.get("refresh", digest(token.refresh_token)))
        self.assertIsNotNone(
            self.run_async(self.auth.load_access_token(renewed.access_token))
        )
        self.run_async(self.auth.revoke_token(access))
        self.assertIsNone(
            self.run_async(self.auth.load_access_token(token.access_token))
        )
        self.store.delete("user", "mpwh")  # signed-out users lose access
        self.assertIsNone(
            self.run_async(self.auth.load_access_token(renewed.access_token))
        )
        other = OAuthClientInformationFull(
            client_id="other", redirect_uris=["https://x.example/cb"]
        )
        self.assertIsNone(
            self.run_async(self.auth.load_refresh_token(other, renewed.refresh_token))
        )
