import os
import unittest
import requests
from unittest.mock import Mock, patch

from src.x_api import x_endpoint

with patch.dict("sys.modules", {"supabase": Mock()}), patch("dotenv.load_dotenv"):
    from src import app, history


def page(*ids, cursor=None):
    response = Mock(status_code=200, is_redirect=False)
    response.json.return_value = {
        "data": {"tweets": [{"id": i} for i in ids]},
        "next_cursor": cursor,
        "has_next_page": bool(cursor),
    }
    return response


@patch.dict(os.environ, {"TWITTER_API_KEY": "old"}, clear=True)
class ProviderTests(unittest.TestCase):
    def test_separacion_de_claves(self):
        url, headers = x_endpoint("/twitter/user/last_tweets")
        self.assertEqual(url, "https://api.twitterapi.io/twitter/user/last_tweets")
        self.assertEqual(headers["X-API-Key"], "old")
        os.environ["X_PROVIDER"] = "blipbird"
        with self.assertRaisesRegex(ValueError, "BLIPBIRD_API_KEY"):
            x_endpoint("/twitter/user/last_tweets")

    @patch("time.sleep")
    @patch.object(requests, "get")
    def test_paginacion_hasta_el_ultimo_id(self, get, sleep):
        os.environ.update(X_PROVIDER="blipbird", BLIPBIRD_API_KEY="new")
        get.side_effect = [page("4", "3", cursor="a"), page("2", "1", cursor="b")]
        tweets = app.fetch_tweets_from_api("demo", "1")
        self.assertEqual([tweet["id"] for tweet in tweets], ["2", "3", "4"])
        self.assertEqual(get.call_args.kwargs["params"]["cursor"], "a")
        for call in get.call_args_list:
            self.assertEqual(call.args[0], "https://api.blipbird.com/twitter/user/last_tweets")
            self.assertEqual(call.kwargs["headers"]["X-API-Key"], "new")
            self.assertFalse(call.kwargs["allow_redirects"])

    @patch("src.history.log_failed_window")
    @patch("src.history.wait_for_request_slot")
    @patch.object(requests, "get")
    def test_historico_no_reintenta_errores_permanentes(self, get, wait, log):
        os.environ.update(X_PROVIDER="blipbird", BLIPBIRD_API_KEY="new")
        get.return_value.status_code = 402
        self.assertEqual(history.run_time_sliced_backfill(100, 200), 0)
        log.assert_called_once()
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertIn("since_time:100 until_time:200", get.call_args.kwargs["params"]["query"])
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "new")
