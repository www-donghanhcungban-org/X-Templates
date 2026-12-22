"""T-4015: lệnh `deploy`/`smoke`/`rollback`/`digest` chạy không có biến khởi động trình thông dịch và nạp thư viện — script
khởi động đặt ngoài checkout không chạy, biến thường (PATH, HOME, khoá của dự án) giữ nguyên, log không chứa giá trị biến."""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_deploy

DIGEST = "d" * 64
STARTUP = (
    "BASH_ENV",
    "ENV",
    "SHELLOPTS",
    "BASHOPTS",
    "PS4",
    "BASH_FUNC_evil%%",
    "LD_PRELOAD",
    "LD_LIBRARY_PATH",
    "LD_AUDIT",
    "DYLD_INSERT_LIBRARIES",
    "PYTHONPATH",
    "PYTHONSTARTUP",
    "PYTHONHOME",
    "NODE_OPTIONS",
    "NODE_PATH",
    "PERL5OPT",
    "PERL5LIB",
    "RUBYOPT",
    "RUBYLIB",
    "JAVA_TOOL_OPTIONS",
    "_JAVA_OPTIONS",
    "JDK_JAVA_OPTIONS",
    # cùng lớp, lô C chứng minh lọt: perl nạp thư viện, `cd` bị dẫn đi, make nhận cờ, bộ chuyển mã, bí danh máy chủ
    "PERLLIB",
    "CDPATH",
    "MAKEFLAGS",
    "MAKEFILES",
    "GCONV_PATH",
    "HOSTALIASES",
    "RUBYGEMS_GEMDEPS",
    # AUD-HAR-479: biến khiến công cụ chạy lệnh hoặc nạp mã/thư viện do phiên chỉ định
    "SSH_ASKPASS",
    "SSH_ASKPASS_REQUIRE",
    "SUDO_ASKPASS",
    "RSYNC_RSH",
    "LESSOPEN",
    "LESSCLOSE",
    "ZDOTDIR",
    "GNUMAKEFLAGS",
    "OPENSSL_CONF",
    "OPENSSL_CONF_INCLUDE",
    "OPENSSL_MODULES",
    "OPENSSL_ENGINES",
    "CLASSPATH",
    "JAVA_OPTS",
    "MAVEN_OPTS",
    "MAVEN_ARGS",
    "GRADLE_OPTS",
    "SBT_OPTS",
    "BUN_OPTIONS",
    "PHPRC",
    "PHP_INI_SCAN_DIR",
    "DOTNET_STARTUP_HOOKS",
    "DOTNET_ADDITIONAL_DEPS",
    "CORECLR_PROFILER_PATH",
    "npm_config_node_options",
    "NPM_CONFIG_NODE_OPTIONS",
    "npm_config_node-options",
    "npm_config_script_shell",
    "npm_config_shell",
    "npm_config_git",
    "npm_config_node_gyp",
    "pnpm_config_script_shell",
)
GIT_CONTROLS = (
    "GIT_CONFIG",
    "GIT_CONFIG_SYSTEM",
    "GIT_CONFIG_GLOBAL",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_NOSYSTEM",
    "GIT_CONFIG_KEY_0",
    "GIT_CONFIG_VALUE_0",
    "GIT_SSH",
    "GIT_SSH_COMMAND",
    "GIT_SSH_VARIANT",
    "GIT_EXEC_PATH",
    "GIT_ASKPASS",
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_TEMPLATE_DIR",
    "GIT_EXTERNAL_DIFF",
    "GIT_FUTURE_OPTION",
)
KEEP = ("PATH", "HOME", "LANG", "AWS_REGION", "DEPLOY_TARGET", "MY_PYTHON_BIN", "NODEJS_VERSION", "LDAP_URL")
KEEP += ("npm_config_registry", "NPM_CONFIG_USERCONFIG", "SSH_AUTH_SOCK", "HTTPS_PROXY", "NODE_EXTRA_CA_CERTS")


class FilterTest(unittest.TestCase):
    def test_startup_and_loader_variables_are_dropped(self):
        src = {**{k: "x" for k in STARTUP}, **{k: "keep" for k in KEEP}, "XT_DEPLOY_OLD": "y"}
        out = xt.deploy_command_env(src)
        self.assertEqual(sorted(out), sorted(KEEP))  # XT_DEPLOY_* cũng bị bỏ như trước (bước gán lại ở `invoke`)

    def test_prefix_families(self):
        src = {"PYTHONUTF8": "1", "LD_BIND_NOW": "1", "DYLD_FALLBACK_LIBRARY_PATH": "x", "BASH_FUNC_f%%": "() { :; }"}
        self.assertEqual(xt.deploy_command_env(src), {})

    def test_git_environment_is_never_inherited(self):
        src = {name: "host" for name in (*GIT_CONTROLS, *xt.GO_GIT_KEEP_ENV, "PATH", "HOME", "GITHUB_ACTIONS")}
        self.assertEqual(xt.deploy_command_env(src), {name: "host" for name in ("PATH", "HOME", "GITHUB_ACTIONS")})

    def test_git_controls_cannot_be_requested_directly(self):
        for name in GIT_CONTROLS:
            with self.subTest(name=name), self.assertRaisesRegex(xt.DeployError, name):
                xt.deploy_command_env({name: "host"}, (name,))
        ca = {name: "fixture" for name in ("GIT_SSL_CAINFO", "GIT_SSL_CAPATH")}
        self.assertEqual(xt.deploy_command_env(ca, tuple(ca)), ca)

    def test_does_not_mutate_input_and_empty_ok(self):
        src = {"BASH_ENV": "/x", "PATH": "/bin"}
        self.assertEqual(xt.deploy_command_env(src), {"PATH": "/bin"})
        self.assertEqual(src, {"BASH_ENV": "/x", "PATH": "/bin"})
        self.assertEqual(xt.deploy_command_env({}), {})


class DroppedNoticeTest(unittest.TestCase):
    """AUD-HAR-479: biến nền tảng đặt (proxy/truststore trong `JAVA_TOOL_OPTIONS`) bị bỏ thì nói ra — tên, không giá trị."""

    def setUp(self):
        xt_deploy.note_dropped.cache_clear()
        self.addCleanup(xt_deploy.note_dropped.cache_clear)

    def notice(self, src, names=None):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            for _ in range(2):  # mỗi lần deploy lọc nhiều lần; nhắc một lần
                xt.deploy_command_env(src, names)
        return err.getvalue()

    def test_names_dropped_variables_once_without_values(self):
        src = {"JAVA_TOOL_OPTIONS": "-Dhttps.proxyHost=giatri", "NODE_OPTIONS": "giatri", "PATH": "/bin"}
        out = self.notice({**src, "GIT_DIR": "giatri", "XT_DEPLOY_OLD": "giatri", "BASH_FUNC_x\x1b[31m%%": "giatri"})
        self.assertEqual(out.count("\n"), 1)
        self.assertIn(": GIT_DIR, JAVA_TOOL_OPTIONS, NODE_OPTIONS —", out)
        self.assertIn("deploy_env_pass", out)
        for hidden in ("giatri", "XT_DEPLOY_OLD", "\x1b"):
            self.assertNotIn(hidden, out)

    def test_silent_when_nothing_dropped_or_allowlist_declared(self):
        self.assertEqual(self.notice({"PATH": "/bin"}), "")
        self.assertEqual(self.notice({"PATH": "/bin", "NODE_OPTIONS": "x"}, ()), "")

    def test_unwritable_stderr_does_not_stop_the_command(self):
        closed = io.StringIO()
        closed.close()
        with contextlib.redirect_stderr(closed):
            self.assertEqual(xt.deploy_command_env({"PATH": "/bin", "NODE_PATH": "x"}), {"PATH": "/bin"})


class InvokeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.base = self.tmp / "repo"
        self.base.mkdir()
        self.out = self.tmp / "outside"
        self.out.mkdir()
        self.marker = self.out / "ran"
        startup = self.out / "startup.sh"
        startup.write_text(f"echo startup >> {self.marker}\n", encoding="utf-8")
        self.startup = startup

    def preview(self, cmd: str) -> xt.DevPreview:
        commands = {"deploy": cmd, "smoke": cmd, "digest": cmd, "rollback": cmd}
        return xt.DevPreview(self.base, self.tmp / "state", 30, {"digest": DIGEST}, "", commands=commands, artifacts=())

    def invoke(self, cmd: str, action: str = "smoke", **env: str):
        with unittest.mock.patch.dict(os.environ, env):
            return self.preview(cmd).invoke(action)

    def test_startup_script_outside_checkout_does_not_run(self):
        result, _ = self.invoke("true", BASH_ENV=str(self.startup), ENV=str(self.startup))
        self.assertEqual(result["exit_code"], 0)
        self.assertFalse(self.marker.exists())

    def test_project_variables_still_reach_the_command(self):
        seen = self.out / "seen"
        cmd = f'printf "%s|%s|%s" "$DEPLOY_TARGET" "$XT_DEPLOY_ENV" "${{LD_PRELOAD-unset}}" > {seen}'
        result, _ = self.invoke(cmd, DEPLOY_TARGET="staging-1", LD_PRELOAD="/tmp/evil.so")
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(seen.read_text(encoding="utf-8"), "staging-1|dev|unset")

    def test_digest_command_also_clean_and_output_is_only_the_hash(self):
        cmd = f"echo {DIGEST}"
        result, digest = self.invoke(
            cmd, "digest", NODE_OPTIONS=f"--require {self.startup}", PYTHONSTARTUP=str(self.startup)
        )
        self.assertEqual((result["exit_code"], digest), (0, DIGEST))
        self.assertFalse(self.marker.exists())

    def test_result_never_carries_variable_values(self):
        secret = "valor-que-no-debe-aparecer"
        result, _ = self.invoke("true", BASH_ENV=secret, LD_PRELOAD=secret)
        self.assertNotIn(secret, repr(result))


if __name__ == "__main__":
    unittest.main()
