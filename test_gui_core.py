import os
import queue
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import gui_core
import app
from gui_core import (
    build_download_args,
    build_ytdlp_common_args,
    check_runtime_tools,
    classify_error,
    cleanup_job_workspace,
    clear_source_work_files,
    count_frames,
    create_job_workspace,
    create_zip,
    detect_platform,
    extract_video_id,
    extract_url_from_input,
    find_deno,
    find_ffmpeg,
    find_ffprobe,
    find_ytdlp,
    format_summary,
    get_safe_output_dir,
    get_subprocess_silent_flags,
    kill_process_tree,
    load_output_folder,
    parse_ffmpeg_progress,
    resolve_task_name,
    resolve_ytdlp_plugin_dir,
    resolve_tool,
    sanitize_task_name,
    save_output_folder,
)


class GuiCoreTests(unittest.TestCase):
    def test_download_command_requests_video_and_audio(self):
        args = build_download_args(["yt-dlp"], "source.mp4", "https://example.com/video")
        self.assertIn("bv*+ba/b", args)
        self.assertIn("--merge-output-format", args)

    def test_download_command_adds_deno_when_available(self):
        args = build_download_args(["yt-dlp"], "source.mp4", "url", r"C:\deno.exe")
        self.assertIn("--js-runtimes", args)
        self.assertEqual(args[args.index("--js-runtimes") + 1], r"deno:C:\deno.exe")

    def test_download_command_works_without_deno(self):
        args = build_download_args(["yt-dlp"], "source.mp4", "url")
        self.assertNotIn("--js-runtimes", args)

    def test_ytdlp_common_args_adds_bundled_plugin_dir(self):
        args = build_ytdlp_common_args(r"C:\deno.exe", r"C:\app")
        self.assertEqual(
            args,
            [
                "--ignore-config",
                "--no-plugin-dirs",
                "--no-remote-components",
                "--plugin-dirs", r"C:\app",
                "--js-runtimes", r"deno:C:\deno.exe",
                "--encoding", "utf-8",
            ],
        )

    def test_download_command_adds_threads_plugin_dir(self):
        args = build_download_args(
            ["yt-dlp"], "source.mp4", "https://www.threads.com/@demo/post/ABC123",
            plugin_dir=r"C:\app",
        )
        self.assertEqual(args[1:4], ["--ignore-config", "--no-plugin-dirs", "--no-remote-components"])
        self.assertEqual(args[4:6], ["--plugin-dirs", r"C:\app"])

    def test_ytdlp_commands_ignore_external_config_plugins_and_remote_components(self):
        args = build_download_args(["yt-dlp"], "source.mp4", "https://example.com/video")
        self.assertEqual(args[1:4], ["--ignore-config", "--no-plugin-dirs", "--no-remote-components"])

    def test_download_command_pins_ffmpeg_and_separates_url(self):
        url = "https://example.com/--playlist-items=1"
        args = build_download_args(
            ["yt-dlp"], "source.mp4", url, ffmpeg_location=r"C:\app\tools\ffmpeg.exe"
        )
        self.assertEqual(args[args.index("--ffmpeg-location") + 1], r"C:\app\tools\ffmpeg.exe")
        self.assertEqual(args[-2:], ["--", url])

    def test_metadata_command_pins_ffmpeg_and_separates_url(self):
        proc = MagicMock(returncode=0)
        proc.communicate.return_value = ("Title\n", "")
        with patch("gui_core.subprocess.Popen", return_value=proc) as run:
            resolve_task_name(
                ["yt-dlp"], "https://example.com/--help", None,
                plugin_dir=r"C:\app\plugins", ffmpeg_location=r"C:\app\tools\ffmpeg.exe",
            )
        command = run.call_args.args[0]
        self.assertEqual(command[-2:], ["--", "https://example.com/--help"])
        self.assertEqual(command[command.index("--ffmpeg-location") + 1], r"C:\app\tools\ffmpeg.exe")

    def test_facebook_download_command_does_not_use_cookies_by_default(self):
        args = build_download_args(
            ["yt-dlp"], "source.mp4", "https://www.facebook.com/reel/1402267627510544/"
        )
        self.assertNotIn("--cookies-from-browser", args)
        self.assertFalse(any("cookie" in arg.lower() for arg in args))

    def test_x_download_command_does_not_use_cookies_by_default(self):
        args = build_download_args(
            ["yt-dlp"], "source.mp4", "https://x.com/historyinmemes/status/1790637656616943991"
        )
        self.assertNotIn("--cookies-from-browser", args)
        self.assertFalse(any("cookie" in arg.lower() for arg in args))

    def test_resolve_ytdlp_plugin_dir_returns_search_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "plugins" / "threads" / "yt_dlp_plugins" / "extractor").mkdir(parents=True)
            self.assertEqual(resolve_ytdlp_plugin_dir(Path(tmp)), str(Path(tmp) / "plugins"))

    def test_resolve_ytdlp_plugin_dir_ignores_unrecognized_plugin_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "plugins" / "unknown" / "yt_dlp_plugins").mkdir(parents=True)
            self.assertIsNone(resolve_ytdlp_plugin_dir(Path(tmp)))

    # --- Share Text URL Extraction & Platform Identification ---

    def test_extract_url_from_share_text_and_trim_trailing_punctuation(self):
        cases = {
            "抖音分享 https://v.douyin.com/abc123/ 复制此链接，": "https://v.douyin.com/abc123/",
            "TikTok: https://www.tiktok.com/@demo/video/1234567890).": "https://www.tiktok.com/@demo/video/1234567890",
            "Facebook Reel：https://www.facebook.com/reel/1402267627510544/。": "https://www.facebook.com/reel/1402267627510544/",
            "Instagram https://www.instagram.com/reel/ABC_def-12/】": "https://www.instagram.com/reel/ABC_def-12/",
        }
        for share_text, expected in cases.items():
            with self.subTest(share_text=share_text):
                self.assertEqual(extract_url_from_input(share_text), expected)

    def test_extract_url_rejects_non_http_and_missing_urls(self):
        for value in ("javascript:alert(1)", "ftp://example.com/video", "只有分享文字沒有網址"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "http:// 或 https://"):
                extract_url_from_input(value)

    def test_extract_url_rejects_multiple_urls_with_clear_message(self):
        value = "https://www.tiktok.com/a https://www.instagram.com/reel/b/"
        with self.assertRaisesRegex(ValueError, "偵測到 2 個網址"):
            extract_url_from_input(value)

    def test_detect_platform_uses_hostname_boundaries(self):
        cases = {
            "https://v.douyin.com/abc/": "抖音",
            "https://vm.tiktok.com/abc/": "TikTok",
            "https://m.facebook.com/reel/1/": "Facebook",
            "https://www.instagram.com/reel/abc/": "Instagram",
            "https://www.threads.net/@demo/post/abc": "Threads",
            "https://mobile.twitter.com/demo/status/1": "X / Twitter",
            "https://youtu.be/abc": "YouTube",
            "https://facebook.com.evil.example/reel/1": "其他網站",
            "https://notinstagram.com/reel/abc": "其他網站",
            "https://evil-tiktok.com/video/1": "其他網站",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(detect_platform(url), expected)

    def test_clear_source_work_files_removes_source_and_part_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / "source.mp4"
            source.write_bytes(b"old")
            source.with_name("source.mp4.part").write_bytes(b"partial")
            other = folder / "other.mp4"
            other.write_bytes(b"keep")
            clear_source_work_files(source)
            self.assertFalse(source.exists())
            self.assertFalse(source.with_name("source.mp4.part").exists())
            self.assertTrue(other.exists())

    def test_clear_source_work_files_allows_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            clear_source_work_files(Path(tmp) / "source.mp4")

    def test_clear_source_work_files_reports_locked_source(self):
        source = Path("source.mp4")
        with patch.object(Path, "unlink", side_effect=OSError("locked")):
            with self.assertRaisesRegex(RuntimeError, "無法清除上一個來源影片"):
                clear_source_work_files(source)

    def test_manual_task_name_is_sanitized_without_downloader_call(self):
        self.assertEqual(resolve_task_name(["unused"], "url", None, "my:video"), "my_video")

    def test_auto_task_name_uses_title(self):
        proc = MagicMock(returncode=0)
        proc.communicate.return_value = ("A\nTitle\n", "")
        with patch("gui_core.subprocess.Popen", return_value=proc) as run:
            self.assertEqual(resolve_task_name(["yt-dlp"], "url", r"C:\deno.exe"), "Title")
            run.assert_called_once()

    def test_invalid_sensitivity_keeps_ui_unlocked(self):
        for value in ("", "not-a-number"):
            with self.subTest(value=value):
                state = MagicMock()
                state.job_running = False
                state.is_cancelled = True
                state.threshold.get.return_value = value
                entry = MagicMock(spec=app.ttk.Entry)
                entry.get.return_value = "https://youtube.com/watch?v=dQw4w9WgXcQ"
                state.url_rows = [{"entry": entry, "platform_text": MagicMock(spec=app.tk.StringVar)}]
                state.images.get.return_value = True
                state.auto_name.get.return_value = True
                state.output.get.return_value = "."
                tools = {name: name for name in ("ffmpeg", "ffprobe", "yt-dlp", "deno")}
                with patch("app.check_runtime_tools", return_value=tools), \
                        patch("app.save_output_folder") as save, \
                        patch("app.messagebox.showwarning") as warning:
                    app.App.start(state)
                warning.assert_called_once()
                self.assertFalse(state.job_running)
                self.assertTrue(state.is_cancelled)
                entry.delete.assert_not_called()
                save.assert_not_called()
                state.start_button.configure.assert_not_called()
                state.start_next_job.assert_not_called()

    def _worker_state(self):
        state = SimpleNamespace(
            is_cancelled=False, active_process=None, active_workspace=None,
            ytdlp_plugin_dir=None, events=queue.Queue(), cancel_button=MagicMock(),
        )
        state._register_process = lambda proc: app.App._register_process(state, proc)
        state._wait_for_process = lambda proc: app.App._wait_for_process(state, proc)
        return state

    def _run_mock_worker(self, state, choices=(False, False, False, 0.3, None)):
        tools = {name: name for name in ("ffmpeg", "ffprobe", "yt-dlp", "deno")}
        with patch("app.create_job_workspace", return_value=Path("mock-workspace")), \
                patch("app.cleanup_job_workspace"):
            app.App.worker(state, "https://youtube.com/watch?v=dQw4w9WgXcQ", Path("."), choices, tools)
        return list(state.events.queue)

    def test_title_lookup_registers_process_and_cancel_terminates_it(self):
        state = self._worker_state()
        proc = MagicMock(returncode=-9)
        observed = []

        def communicate(*, timeout):
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 30)
            observed.append(state.active_process)
            app.App.cancel(state)
            return "", "cancelled"

        proc.communicate.side_effect = communicate
        result = subprocess.CompletedProcess([], 0, "Title\n", "")
        with patch("gui_core.subprocess.Popen", return_value=proc), \
                patch("gui_core.subprocess.run", return_value=result), \
                patch("gui_core.kill_process_tree") as title_kill, \
                patch("app.kill_process_tree") as cancel_kill, \
                patch("app.popen_silent", side_effect=AssertionError("download must not start")):
            events = self._run_mock_worker(state)
        self.assertEqual(observed, [proc])
        cancel_kill.assert_called_once_with(proc)
        title_kill.assert_called_once_with(proc)
        proc.kill.assert_called_once()
        proc.wait.assert_called_once_with(timeout=5)
        self.assertIsNone(state.active_process)
        self.assertIn(("cancelled", None), events)

    def test_title_lookup_timeout_kills_process_and_clears_registration(self):
        state = self._worker_state()
        proc = MagicMock()
        proc.communicate.side_effect = subprocess.TimeoutExpired(["yt-dlp"], 30)
        result = subprocess.CompletedProcess([], 0, "Title\n", "")
        with patch("gui_core.subprocess.Popen", return_value=proc), \
                patch("gui_core.subprocess.run", return_value=result), \
                patch("gui_core.kill_process_tree") as kill, \
                patch("app.popen_silent", side_effect=AssertionError("download must not start")):
            events = self._run_mock_worker(state)
        proc.communicate.assert_called_once_with(timeout=30)
        kill.assert_called_once_with(proc)
        proc.kill.assert_called_once()
        proc.wait.assert_called_once_with(timeout=5)
        self.assertIsNone(state.active_process)
        errors = [value["raw_error"] for kind, value in events if kind == "error"]
        self.assertEqual(len(errors), 1)
        self.assertIn("timed out", errors[0])

    def test_cancel_around_download_registration_terminates_before_wait(self):
        for timing in ("before_registration", "after_registration"):
            with self.subTest(timing=timing):
                state = self._worker_state()
                proc = MagicMock()
                killed = []

                def start_process(*args, **kwargs):
                    if timing == "before_registration":
                        app.App.cancel(state)
                    return proc

                class Stdout:
                    def __iter__(self):
                        if timing == "before_registration":
                            self_outer.assertIn(proc, killed)
                        else:
                            # Reproduce a cancellation after assignment and at EOF.
                            state.is_cancelled = True
                        return iter(())

                self_outer = self
                proc.stdout = Stdout()

                def wait(*, timeout):
                    self.assertGreater(timeout, 0)
                    self.assertLessEqual(timeout, 5)
                    self.assertIn(proc, killed)
                    return -9

                proc.wait.side_effect = wait
                with patch("app.resolve_task_name", return_value="Title"), \
                        patch("app.popen_silent", side_effect=start_process), \
                        patch("app.kill_process_tree", side_effect=lambda p: killed.append(p)):
                    events = self._run_mock_worker(state)
                proc.wait.assert_called_once_with(timeout=5)
                self.assertIn(("cancelled", None), events)
                self.assertIsNone(state.active_process)

    def test_cancel_wait_timeout_escalates_to_kill_and_bounded_wait(self):
        state = self._worker_state()
        proc = MagicMock(stdout=iter(()))

        def start_process(*args, **kwargs):
            state.is_cancelled = True
            return proc

        def wait(*, timeout):
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 5)
            if not proc.kill.called:
                raise subprocess.TimeoutExpired(["yt-dlp"], timeout)
            return -9

        proc.wait.side_effect = wait
        with patch("app.resolve_task_name", return_value="Title"), \
                patch("app.popen_silent", side_effect=start_process), \
                patch("app.kill_process_tree") as kill:
            events = self._run_mock_worker(state)
        self.assertEqual(proc.wait.call_count, 2)
        proc.kill.assert_called_once()
        self.assertTrue(kill.called)
        self.assertIn(("cancelled", None), events)
        self.assertIsNone(state.active_process)

    def _run_downloads(self, results):
        """Run the worker against scripted yt-dlp results; return (events, download starts)."""
        state = self._worker_state()
        procs = []
        for code, lines in results:
            proc = MagicMock(stdout=iter(lines))
            proc.wait.return_value = code
            procs.append(proc)
        with tempfile.TemporaryDirectory() as folder, \
                patch("app.resolve_task_name", return_value="Title"), \
                patch("app.get_safe_output_dir", return_value=Path(folder) / "Title"), \
                patch("app.popen_silent", side_effect=procs) as popen:
            events = self._run_mock_worker(state)
        return events, popen.call_count

    def test_download_retries_after_http_403(self):
        forbidden = (1, ["ERROR: unable to download video data: HTTP Error 403: Forbidden\n"])
        events, starts = self._run_downloads([forbidden, (0, ["[download] 100% of 1MiB\n"])])
        kinds = [kind for kind, _ in events]
        self.assertEqual(starts, 2)
        self.assertIn("success", kinds)
        self.assertNotIn("error", kinds)

    def test_download_403_retries_are_bounded_and_report_cause(self):
        forbidden = "ERROR: unable to download video data: HTTP Error 403: Forbidden\n"
        events, starts = self._run_downloads([(1, [forbidden])] * app.DOWNLOAD_ATTEMPTS)
        self.assertEqual(starts, app.DOWNLOAD_ATTEMPTS)
        errors = [value for kind, value in events if kind == "error"]
        self.assertEqual(len(errors), 1)
        self.assertIn("HTTP Error 403", errors[0]["raw_error"])
        self.assertIn("403", errors[0]["user_msg"])

    def test_download_does_not_retry_other_failures(self):
        events, starts = self._run_downloads([(1, ["ERROR: Video unavailable\n"])])
        self.assertEqual(starts, 1)
        self.assertIn("error", [kind for kind, _ in events])

    def test_extract_video_id_normalizes_trailing_hostname_dot(self):
        cases = {
            "https://WWW.FACEBOOK.COM./reel/1402267627510544/": ("Facebook", "1402267627510544"),
            "https://WWW.YOUTU.BE./dQw4w9WgXcQ": ("YouTube", "dQw4w9WgXcQ"),
            "https://WWW.YOUTUBE.COM./watch?v=dQw4w9WgXcQ": ("YouTube", "dQw4w9WgXcQ"),
            "https://WWW.THREADS.COM./@demo/post/ABC123": ("Threads", "ABC123"),
        }
        for url, (platform, video_id) in cases.items():
            with self.subTest(url=url):
                self.assertEqual(detect_platform(url), platform)
                self.assertEqual(extract_video_id(url), video_id)

    def test_extract_video_id_restricts_fallback_to_platform_hosts(self):
        urls = (
            "https://evil.example.com/watch?v=XXXXXXXXXXX",
            "https://youtube.com.evil.example/shorts/XXXXXXXXXXX",
            "https://evil.example.com/youtu.be/XXXXXXXXXXX",
            "https://evil.example.com/threads.com/@demo/post/ABC123",
            "https://threads.com/watch?v=XXXXXXXXXXX",
            "https://youtube.com/threads.com/@demo/post/ABC123",
            "https://instagram.com/watch?v=XXXXXXXXXXX",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertIsNone(extract_video_id(url))

    def test_sanitize_task_name_removes_illegal_characters(self):
        self.assertEqual(sanitize_task_name('foo:bar*baz?test"one<two>three|four'), "foo_bar_baz_test_one_two_three_four")
        self.assertEqual(sanitize_task_name("   .name.  "), "name")
        self.assertEqual(sanitize_task_name(""), "video")

    # --- Tool Resolver & Priority Tests ---

    def test_resolve_tool_bundled_in_tools_has_top_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            bundled_tools = app_dir / "tools"
            bundled_tools.mkdir(parents=True)
            bundled_bin = bundled_tools / "ffmpeg.exe"
            bundled_bin.write_text("fake binary")

            with patch("shutil.which", return_value=r"C:\Windows\System32\ffmpeg.exe"):
                resolved = resolve_tool("ffmpeg", app_dir=app_dir)
                self.assertEqual(resolved, str(bundled_bin.resolve()))

    def test_resolve_tool_bundled_in_app_dir_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            bundled_bin = app_dir / "ffmpeg.exe"
            bundled_bin.write_text("fake binary")

            with patch("shutil.which", return_value=r"C:\Windows\System32\ffmpeg.exe"):
                resolved = resolve_tool("ffmpeg", app_dir=app_dir)
                self.assertEqual(resolved, str(bundled_bin.resolve()))

    def test_resolve_tool_falls_back_to_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)  # Empty app_dir, no bundled tools
            with patch("shutil.which", return_value=r"C:\tools\ffmpeg.exe"):
                resolved = resolve_tool("ffmpeg", app_dir=app_dir)
                self.assertEqual(resolved, str(Path(r"C:\tools\ffmpeg.exe").resolve()))

    def test_resolve_tool_missing_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            with patch("shutil.which", return_value=None), patch.dict("os.environ", {"LOCALAPPDATA": "", "APPDATA": ""}):
                self.assertIsNone(resolve_tool("ffmpeg", app_dir=app_dir))
                self.assertIsNone(resolve_tool("nonexistent", app_dir=app_dir))

    def test_check_runtime_tools_returns_all_keys(self):
        with patch("gui_core.resolve_tool") as mock_resolve:
            mock_resolve.side_effect = lambda name, app_dir=None: f"/resolved/{name}"
            tools = check_runtime_tools()
            self.assertEqual(tools["ffmpeg"], "/resolved/ffmpeg")
            self.assertEqual(tools["ffprobe"], "/resolved/ffprobe")
            self.assertEqual(tools["yt-dlp"], "/resolved/yt-dlp")
            self.assertEqual(tools["deno"], "/resolved/deno")

    def test_find_ytdlp_from_path(self):
        with patch("shutil.which", return_value=r"C:\tools\yt-dlp.exe"):
            self.assertEqual(find_ytdlp(), str(Path(r"C:\tools\yt-dlp.exe").resolve()))

    def test_find_ytdlp_from_localappdata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Programs/Python/Python313/Scripts/yt-dlp.exe"
            path.parent.mkdir(parents=True)
            path.touch()
            with patch.dict("os.environ", {"LOCALAPPDATA": tmp, "APPDATA": ""}, clear=False), patch("shutil.which", return_value=None):
                self.assertEqual(find_ytdlp(), str(path.resolve()))

    def test_find_ytdlp_from_appdata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Python/Python313/Scripts/yt-dlp.exe"
            path.parent.mkdir(parents=True)
            path.touch()
            with patch.dict("os.environ", {"LOCALAPPDATA": "", "APPDATA": tmp}, clear=False), patch("shutil.which", return_value=None):
                self.assertEqual(find_ytdlp(), str(path.resolve()))

    def test_find_ytdlp_missing(self):
        with patch("shutil.which", return_value=None), patch.dict("os.environ", {"LOCALAPPDATA": "", "APPDATA": ""}, clear=False):
            self.assertIsNone(find_ytdlp())

    def test_find_deno_from_path(self):
        with patch("shutil.which", return_value=r"C:\deno.exe"):
            self.assertEqual(find_deno(), str(Path(r"C:\deno.exe").resolve()))

    def test_find_deno_from_user_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".deno/bin/deno.exe"
            path.parent.mkdir(parents=True)
            path.touch()
            with patch("shutil.which", return_value=None), patch("pathlib.Path.home", return_value=Path(tmp)):
                self.assertEqual(find_deno(), str(path.resolve()))

    def test_find_deno_missing(self):
        with patch("shutil.which", return_value=None), patch("pathlib.Path.home", return_value=Path(tempfile.mkdtemp())):
            self.assertIsNone(find_deno())

    # --- Windows Silent Process Flags ---

    def test_text_pipes_decode_utf8_tool_output(self):
        script = "import sys; sys.stderr.buffer.write(bytes.fromhex(sys.argv[1])); raise SystemExit(1)"
        message = "開啟失敗：描画影片🎬.mp4"
        proc = gui_core.popen_silent(
            [sys.executable, "-c", script, message.encode("utf-8").hex()],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.assertEqual(proc.communicate(timeout=30)[1], message)

    def test_text_pipes_survive_undecodable_bytes(self):
        script = "import sys; sys.stdout.buffer.write(bytes([255]) + b'ok')"
        proc = gui_core.popen_silent([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
        self.assertEqual(proc.communicate(timeout=30)[0], "\ufffdok")

    def test_ytdlp_output_encoding_matches_pipe_decoding(self):
        args = gui_core.build_ytdlp_common_args()
        self.assertEqual(args[args.index("--encoding") + 1], "utf-8")

    def test_silent_subprocess_flags(self):
        flags = get_subprocess_silent_flags()
        if sys.platform == "win32":
            self.assertIn("creationflags", flags)
            self.assertEqual(flags["creationflags"] & subprocess.CREATE_NO_WINDOW, subprocess.CREATE_NO_WINDOW)
            self.assertIn("startupinfo", flags)
            si = flags["startupinfo"]
            self.assertTrue(si.dwFlags & subprocess.STARTF_USESHOWWINDOW)
            self.assertEqual(si.wShowWindow, 0)
        else:
            self.assertEqual(flags, {})

    # --- Job Workspace Isolation & Frame Counting ---

    def test_create_and_cleanup_job_workspace(self):
        ws = create_job_workspace()
        self.assertTrue(ws.is_dir())
        self.assertTrue((ws / "frames").is_dir())
        cleanup_job_workspace(ws)
        self.assertFalse(ws.exists())

    def test_cleanup_job_workspace_none_safe(self):
        cleanup_job_workspace(None)

    def test_count_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(count_frames(folder), 0)
            (folder / "frame_0001.png").touch()
            (folder / "frame_0002.png").touch()
            (folder / "other.txt").touch()
            self.assertEqual(count_frames(folder), 2)

    def test_old_images_do_not_pollute_new_job_zip(self):
        """Verify that a second job never contains remnants of a previous run."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Job 1: 15 frames
            ws1 = root / "ws1"
            ws1_frames = ws1 / "frames"
            ws1_frames.mkdir(parents=True)
            for i in range(1, 16):
                (ws1_frames / f"frame_{i:04d}.png").write_bytes(f"job1_frame{i}".encode())
            zip1 = create_zip(ws1_frames, target_zip=ws1 / "test_screenshots.zip")
            self.assertEqual(count_frames(ws1_frames), 15)

            # Job 2: 5 frames
            ws2 = root / "ws2"
            ws2_frames = ws2 / "frames"
            ws2_frames.mkdir(parents=True)
            for i in range(1, 6):
                (ws2_frames / f"frame_{i:04d}.png").write_bytes(f"job2_frame{i}".encode())
            zip2 = create_zip(ws2_frames, target_zip=ws2 / "test_screenshots.zip")
            self.assertEqual(count_frames(ws2_frames), 5)

            # Open zip2 and check exact file list
            from zipfile import ZipFile
            with ZipFile(zip2, "r") as z:
                names = z.namelist()
                self.assertEqual(len(names), 5)
                self.assertEqual(names, [f"frame_{i:04d}.png" for i in range(1, 6)])

    def test_create_zip_contains_extracted_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "frame_0001.png").write_bytes(b"one")
            (folder / "frame_0002.png").write_bytes(b"two")
            archive = create_zip(folder)
            self.assertTrue(archive.exists())
            self.assertEqual(archive.name, folder.name + ".zip")

    def test_parse_ffmpeg_progress_returns_percentage(self):
        self.assertEqual(parse_ffmpeg_progress("frame=  120 fps=30 time=00:01:00.00"), 50)
        self.assertIsNone(parse_ffmpeg_progress("random noise"))

    def test_output_folder_is_remembered(self):
        original = gui_core.SETTINGS_FILE
        with tempfile.TemporaryDirectory() as tmp:
            gui_core.SETTINGS_FILE = Path(tmp) / "settings.json"
            save_output_folder("C:/Videos/frames")
            self.assertEqual(load_output_folder(), "C:/Videos/frames")
        gui_core.SETTINGS_FILE = original

    # --- Error Classification Tests ---

    def test_classify_error_recognizes_common_issues(self):
        self.assertIn("403 Forbidden", classify_error("HTTP Error 403: Forbidden"))
        self.assertIn("私人影片", classify_error("This video is a private video. Sign in to view"))
        self.assertIn("不存在或已被移除", classify_error("ERROR: Video unavailable 404"))
        self.assertIn("硬碟儲存空間不足", classify_error("No space left on device"))
        self.assertIn("存取被拒", classify_error("Permission denied: 'C:\\test'"))
        self.assertIn("網路連線失敗", classify_error("Network connection timed out"))
        self.assertIn("Deno", classify_error("yt-dlp requested js-runtimes deno"))
        self.assertIn("FFmpeg", classify_error("ffmpeg returned exit code 1"))
        self.assertIn("Threads", classify_error('Post "ABC" was not found. It may be private or login-gated.'))
        self.assertIn("沒有可下載的影片", classify_error('Post "ABC" has no downloadable video (an image post)'))

    def test_classify_error_recognizes_x_failures(self):
        self.assertIn("受保護", classify_error("[twitter] You are not authorized to view this protected tweet"))
        self.assertIn("限制請求頻率", classify_error("[twitter] HTTP Error 429: Too Many Requests"))
        self.assertIn("沒有可下載的影片", classify_error("[twitter] No video could be found in this tweet"))
        self.assertIn("已刪除", classify_error("[twitter] Tweet unavailable: not found"))
        self.assertIn("X 拒絕存取", classify_error("[twitter] HTTP Error 403: Forbidden"))

    def test_classify_error_recognizes_facebook_failures(self):
        self.assertIn("需要登入", classify_error("[facebook] Login required to view this video"))
        self.assertIn("Facebook 拒絕存取", classify_error("[facebook] HTTP Error 403: Forbidden"))
        self.assertIn("頁面解析失敗", classify_error("[facebook] Cannot parse data"))
        self.assertIn("已刪除或目前不可見", classify_error("[facebook] Video unavailable: deleted"))
        self.assertIn("不會自動讀取瀏覽器 cookies", classify_error("[facebook] Failed to decrypt browser cookies"))
        self.assertIn("限制請求頻率", classify_error("[facebook] HTTP Error 429: Too Many Requests"))

    def test_classify_error_recognizes_tiktok_failures(self):
        self.assertIn("不會自動讀取瀏覽器 cookies", classify_error("[TikTok] Fresh cookies are needed"))
        self.assertIn("限制請求頻率", classify_error("[TikTok] HTTP Error 429: Too Many Requests"))
        self.assertIn("平台端限制", classify_error("[TikTok] Your IP address is blocked from accessing this post"))
        self.assertIn("不存在", classify_error("[TikTok] Video unavailable: deleted"))
        self.assertIn("解析失敗", classify_error("[TikTok] Unable to extract video data"))

    def test_classify_error_recognizes_douyin_failures(self):
        self.assertIn("不會自動讀取瀏覽器 cookies", classify_error("[Douyin] Fresh cookies are needed"))
        self.assertIn("限制請求頻率", classify_error("[Douyin] HTTP Error 429"))
        self.assertIn("平台端限制", classify_error("[Douyin] HTTP Error 403: Forbidden"))
        self.assertIn("不存在", classify_error("[Douyin] Video not found"))
        self.assertIn("解析失敗", classify_error("[Douyin] Cannot parse data"))

    def test_classify_error_recognizes_instagram_failures(self):
        self.assertIn("不會自動讀取瀏覽器 cookies", classify_error("[Instagram] Login required; use cookies"))
        self.assertIn("限制請求頻率", classify_error("[Instagram] HTTP Error 429"))
        self.assertIn("不存在", classify_error("[Instagram] Reel not found"))
        self.assertIn("解析失敗", classify_error("[Instagram] Unable to extract video data"))

    # --- Summary Formatter ---

    def test_format_summary(self):
        summary = format_summary(elapsed_seconds=92.5, frame_count=38, has_mp4=True, has_mp3=False, has_zip=True)
        self.assertIn("1 分 32 秒", summary)
        self.assertIn("38 張", summary)
        self.assertIn("MP4 影片：已儲存", summary)
        self.assertIn("MP3 音訊：未選擇", summary)
        self.assertIn("圖片 ZIP：已建立", summary)

    # --- Safe Output Directory & Video ID Tests ---

    def test_extract_video_id(self):
        from gui_core import extract_video_id
        self.assertEqual(extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(extract_video_id("https://youtu.be/dQw4w9WgXcQ?t=10"), "dQw4w9WgXcQ")
        self.assertEqual(extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(
            extract_video_id("https://www.threads.com/@demo/post/DaGcWDwj8tW"),
            "DaGcWDwj8tW",
        )
        self.assertEqual(
            extract_video_id("https://www.threads.net/t/C8Xw3vLxabc"),
            "C8Xw3vLxabc",
        )
        self.assertEqual(
            extract_video_id("https://www.threads.com/share/_srJIVx6G/"),
            "_srJIVx6G",
        )
        self.assertEqual(
            extract_video_id("https://www.facebook.com/reel/1402267627510544/"),
            "1402267627510544",
        )
        self.assertEqual(
            extract_video_id("https://www.facebook.com/watch/?v=1402267627510544"),
            "1402267627510544",
        )
        self.assertEqual(
            extract_video_id("https://www.facebook.com/BikeMuenchen/videos/1402267627510544/"),
            "1402267627510544",
        )
        self.assertEqual(extract_video_id("https://fb.watch/OVML2ry9RR/"), "OVML2ry9RR")
        self.assertEqual(
            extract_video_id("https://x.com/historyinmemes/status/1790637656616943991"),
            "1790637656616943991",
        )
        self.assertEqual(
            extract_video_id("https://twitter.com/CTVJLaidlaw/status/1600649710662213632/video/2"),
            "1600649710662213632",
        )
        self.assertEqual(
            extract_video_id("https://x.com/i/web/status/2001950365332455490"),
            "2001950365332455490",
        )
        self.assertEqual(
            extract_video_id("https://twitter.com/i/videos/tweet/705235433198714880"),
            "705235433198714880",
        )
        self.assertEqual(
            extract_video_id("https://www.tiktok.com/@demo/video/7481234567890123456"),
            "7481234567890123456",
        )
        self.assertEqual(
            extract_video_id("https://www.douyin.com/video/7481234567890123456"),
            "7481234567890123456",
        )
        self.assertEqual(
            extract_video_id("https://www.instagram.com/reel/ABC_def-12/"),
            "ABC_def-12",
        )
        self.assertIsNone(extract_video_id("https://example.com/video.mp4"))

    def test_get_safe_output_dir_allocates_fresh_and_sequential_dirs(self):
        from gui_core import get_safe_output_dir
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            # 1. Fresh directory
            d1 = get_safe_output_dir(base, "Test Video", "abc12345678")
            self.assertEqual(d1.name, "Test Video [abc12345678]")
            d1.mkdir()
            (d1 / "important_file.txt").write_text("do not touch")

            # 2. Same video processed again: must allocate (2) without touching d1
            d2 = get_safe_output_dir(base, "Test Video", "abc12345678")
            self.assertEqual(d2.name, "Test Video [abc12345678] (2)")
            d2.mkdir()

            # 3. Processed third time: must allocate (3)
            d3 = get_safe_output_dir(base, "Test Video", "abc12345678")
            self.assertEqual(d3.name, "Test Video [abc12345678] (3)")

            # Verify existing data untouched
            self.assertTrue((d1 / "important_file.txt").exists())
            self.assertEqual((d1 / "important_file.txt").read_text(), "do not touch")

    def test_facebook_output_folder_uses_video_id_and_preserves_previous_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            url = "https://www.facebook.com/reel/1402267627510544/"
            video_id = extract_video_id(url)
            first = get_safe_output_dir(base, "Public Reel", video_id)
            self.assertEqual(first.name, "Public Reel [1402267627510544]")
            first.mkdir()
            marker = first / "keep.txt"
            marker.write_text("previous run", encoding="utf-8")

            second = get_safe_output_dir(base, "Public Reel", video_id)
            self.assertEqual(second.name, "Public Reel [1402267627510544] (2)")
            second.mkdir()

            self.assertEqual(marker.read_text(encoding="utf-8"), "previous run")

    def test_x_output_folder_uses_status_id_and_preserves_previous_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            url = "https://x.com/historyinmemes/status/1790637656616943991"
            video_id = extract_video_id(url)
            first = get_safe_output_dir(base, "Public X Video", video_id)
            self.assertEqual(first.name, "Public X Video [1790637656616943991]")
            first.mkdir()
            marker = first / "keep.txt"
            marker.write_text("previous run", encoding="utf-8")

            second = get_safe_output_dir(base, "Public X Video", video_id)
            self.assertEqual(second.name, "Public X Video [1790637656616943991] (2)")
            self.assertEqual(marker.read_text(encoding="utf-8"), "previous run")

    def test_threads_plugin_is_vendored(self):
        plugin_path = Path(__file__).parent / "plugins" / "threads" / "yt_dlp_plugins" / "extractor" / "threads.py"
        self.assertTrue(plugin_path.is_file())
        self.assertIn("class ThreadsIE", plugin_path.read_text(encoding="utf-8"))

    def test_tools_manifest_integrity(self):
        import json
        manifest_path = Path(__file__).parent / "scripts" / "tools_manifest.json"
        self.assertTrue(manifest_path.is_file(), "tools_manifest.json must exist")
        data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        for tool in ("yt-dlp", "deno", "ffmpeg"):
            self.assertIn(tool, data)
            self.assertTrue(data[tool]["version"])
            self.assertTrue(data[tool]["url"].startswith("https://"))
            self.assertEqual(len(data[tool]["sha256"]), 64, f"Invalid SHA-256 length for {tool}")

    def test_build_packages_license_and_tool_source_metadata(self):
        build_script = (Path(__file__).parent / "scripts" / "build.ps1").read_text(encoding="utf-8-sig")
        for required_name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "tools_manifest.json", "licenses\\yt-dlp"):
            self.assertIn(required_name, build_script)
        notices = (Path(__file__).parent / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8-sig")
        self.assertIn("GPLv3-or-later", notices)
        self.assertIn("2026.08.19/THIRD_PARTY_LICENSES.txt", notices)
        yt_dlp_licenses = Path(__file__).parent / "licenses" / "yt-dlp"
        self.assertIn("public domain", (yt_dlp_licenses / "LICENSE.txt").read_text(encoding="utf-8"))
        third_party = (yt_dlp_licenses / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        self.assertIn("PyInstaller-bundled executables", third_party)
        self.assertIn("GNU GENERAL PUBLIC LICENSE", third_party)

    # --- Process Killing Pure Logic ---

    def test_kill_process_tree_handles_none_and_terminated(self):
        kill_process_tree(None)
        mock_proc = MagicMock()
        mock_proc.poll.return_value = 0
        kill_process_tree(mock_proc)
        mock_proc.kill.assert_not_called()


if __name__ == "__main__":
    unittest.main()

