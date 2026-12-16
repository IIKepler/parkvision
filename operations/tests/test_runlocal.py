from io import StringIO
from unittest.mock import MagicMock, patch

from django.core.management.base import CommandError
from django.db import OperationalError
from django.test import SimpleTestCase, override_settings

from operations.management.commands import runlocal


class ProcessorLockTests(SimpleTestCase):
    def test_available_lock_is_released_even_with_stale_heartbeat(self):
        with patch.object(runlocal, "connection") as connection:
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = (True,)
            self.assertFalse(runlocal.processor_running())
            cursor.execute.assert_called_with("SELECT pg_advisory_unlock(%s)", [runlocal.LOCK_ID])

    def test_active_process_lock_is_not_released(self):
        with patch.object(runlocal, "connection") as connection:
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.fetchone.return_value = (False,)
            self.assertTrue(runlocal.processor_running())
            cursor.execute.assert_called_once_with("SELECT pg_try_advisory_lock(%s)", [runlocal.LOCK_ID])


@override_settings(LOCAL_HTTP=True, LIVE_INFERENCE="local")
class RunLocalTests(SimpleTestCase):
    def setUp(self):
        self.command = runlocal.Command(stdout=StringIO())
        for name in [
            "connection",
            "socket",
            "processor_running",
            "call_command",
            "subprocess",
            "stop_child",
            "time",
        ]:
            patcher = patch.object(runlocal, name)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        weights = patch.object(runlocal.settings, "VISION_MODEL_PATH")
        weights.start().is_file.return_value = True
        self.addCleanup(weights.stop)
        self.processor_running.return_value = False
        self.worker, self.live, self.web = MagicMock(), MagicMock(), MagicMock()
        self.worker.poll.return_value = self.live.poll.return_value = self.web.poll.return_value = None
        self.subprocess.Popen.side_effect = [self.worker, self.live, self.web]
        self.time.sleep.side_effect = KeyboardInterrupt

    def test_starts_both_and_stops_only_owned_processes(self):
        self.command.handle(port=8000)
        calls = self.subprocess.Popen.call_args_list
        self.assertEqual(calls[0].args[0][-2:], ["manage.py", "analyze_videos"])
        self.assertEqual(calls[1].args[0][-2:], ["manage.py", "monitor_live_camera"])
        self.assertIn("uvicorn", calls[2].args[0])
        self.assertIn("127.0.0.1", calls[2].args[0])
        self.assertEqual(
            [call.args[0] for call in self.stop_child.call_args_list], [self.web, self.live, self.worker]
        )

    def test_reuses_existing_worker_without_stopping_it(self):
        self.processor_running.return_value = True
        self.command.handle(port=8001)
        self.subprocess.Popen.assert_called_once()
        self.assertIn("uvicorn", self.subprocess.Popen.call_args.args[0])
        self.stop_child.assert_called_once_with(self.worker)

    @override_settings(LIVE_INFERENCE="browser")
    @patch("operations.browser_inference.asset_path")
    def test_browser_has_no_server_model_process(self, asset):
        asset.return_value.is_file.return_value = True
        self.command.handle(port=8000)
        calls = self.subprocess.Popen.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].args[0][-1], "monitor_live_camera")
        self.assertIn("uvicorn", calls[1].args[0])

    @override_settings(LIVE_INFERENCE="remote")
    def test_remote_starts_live_without_local_weights(self):
        runlocal.settings.VISION_MODEL_PATH.is_file.return_value = False
        self.command.handle(port=8000)
        calls = self.subprocess.Popen.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].args[0][-1], "monitor_live_camera")
        self.assertIn("uvicorn", calls[1].args[0])

    def test_worker_exit_does_not_leave_web_running_alone(self):
        self.worker.poll.return_value = 1
        with self.assertRaisesMessage(CommandError, "YOLO se detuvo"):
            self.command.handle(port=8000)
        self.assertEqual(self.stop_child.call_count, 3)

    def test_failed_web_launch_cleans_up_worker(self):
        self.subprocess.Popen.side_effect = [self.worker, OSError("launch failed")]
        with self.assertRaises(OSError):
            self.command.handle(port=8000)
        self.stop_child.assert_called_once_with(self.worker)

    def test_database_unavailable_does_not_start_children(self):
        self.connection.ensure_connection.side_effect = OperationalError("offline")
        with self.assertRaisesMessage(CommandError, "PostgreSQL no responde"):
            self.command.handle(port=8000)
        self.subprocess.Popen.assert_not_called()

    def test_busy_port_does_not_start_children(self):
        self.socket.socket.return_value.__enter__.return_value.bind.side_effect = OSError("busy")
        with self.assertRaisesMessage(CommandError, "no está disponible"):
            self.command.handle(port=8000)
        self.subprocess.Popen.assert_not_called()

    @override_settings(LOCAL_HTTP=False)
    def test_no_insecure_network_configuration(self):
        with self.assertRaisesMessage(CommandError, "PARKVISION_LOCAL_HTTP"):
            self.command.handle(port=8000)
        self.subprocess.Popen.assert_not_called()
