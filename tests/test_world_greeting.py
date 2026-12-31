import struct
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from wowcli.cli import MSG_VERIFY_CONNECTIVITY, WorldClient, _open_world, relog_client


class WorldGreetingTests(unittest.TestCase):
    def greeting(self, **options):
        world = Mock()
        world.recv_exact.side_effect = [struct.pack("<HH", 2, MSG_VERIFY_CONNECTIVITY), b""]
        world.read_packet.side_effect = EOFError("end of greeting fixture")
        with self.assertRaises(EOFError):
            WorldClient.handshake(world, b"", **options)
        world.s.sendall.assert_called_once()
        return world.s.sendall.call_args.args[0]

    def test_default_keeps_loa_padding(self):
        self.assertEqual(self.greeting(), b"\x2f\x00WORLD OF WARCRAFT CONNECTION - CLIENT TO SERVER\x00")

    def test_emucoach_sends_only_declared_bytes(self):
        self.assertEqual(self.greeting(world_greeting="emucoach"),
                         b"\x2f\x00WORLD OF WARCRAFT CONNECTION - CLIENT TO SERVER")

    def test_emucoach_selected_on_open_and_relog(self):
        args = SimpleNamespace(host="realm", auth_port=3724, world_port=8085, account="sample",
                               password="", realm=1, interactive=True, plugin_host=None,
                               bf_accept=False, log_movement=False, world_greeting="emucoach")
        with patch("wowcli.cli.WorldClient") as client, patch("wowcli.cli.auth_login", return_value=b"key"):
            world = _open_world(args, b"key", None)
            world.handshake.assert_called_once_with(b"key", realm_id=1, world_greeting="emucoach")
            world.char_guid = 7
            world.char_name = "Aster"
            world.logout.return_value = True
            replacement = Mock()
            replacement.char_enum.return_value = []
            client.return_value = replacement
            with self.assertRaises(ConnectionError):
                relog_client(world, args, wait=0)
            replacement.handshake.assert_called_once_with(b"key", realm_id=1, world_greeting="emucoach")
