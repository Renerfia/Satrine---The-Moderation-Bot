import os
import unittest
from unittest.mock import Mock, patch

from coc_features.coc_war import get_members_with_remaining_attacks


class GetMembersWithRemainingAttacksTests(unittest.TestCase):
    @patch.dict(os.environ, {"COC_API_TOKEN": "test-token"})
    @patch("coc_features.coc_war.requests.get")
    def test_calls_live_api_and_returns_unattacked_members(self, mock_get):
        response = Mock()
        response.json.return_value = {
            "state": "inWar",
            "attacksPerMember": 2,
            "clan": {
                "members": [
                    {"tag": "#PLAYER1", "name": "Player One", "attacks": []}
                ]
            },
        }
        mock_get.return_value = response

        members = get_members_with_remaining_attacks("2uqqj088p")

        mock_get.assert_called_once_with(
            "https://api.clashofclans.com/v1/clans/%232UQQJ088P/currentwar",
            headers={"Authorization": "Bearer test-token"},
            timeout=15,
        )
        self.assertEqual(
            members,
            [
                {
                    "tag": "#PLAYER1",
                    "name": "Player One",
                    "remaining_attacks": 2,
                }
            ],
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_requires_official_api_token(self):
        with self.assertRaisesRegex(RuntimeError, "COC_API_TOKEN"):
            get_members_with_remaining_attacks("2UQQJ088P")

    @patch.dict(os.environ, {"COC_API_TOKEN": "test-token"})
    @patch("coc_features.coc_war.requests.get")
    def test_does_not_report_during_preparation(self, mock_get):
        response = Mock()
        response.json.return_value = {"state": "preparation"}
        mock_get.return_value = response

        self.assertEqual(get_members_with_remaining_attacks("2UQQJ088P"), [])


if __name__ == "__main__":
    unittest.main()
