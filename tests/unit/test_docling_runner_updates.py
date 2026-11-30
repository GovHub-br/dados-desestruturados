"""Exercise real shell functions with fake Python; never touch launchd or pip."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
UPDATER = ROOT / "infra/docling-runner/macos/atualizar-runner.sh"
LAUNCHER = ROOT / "infra/docling-runner/macos/run-runner.sh"


def function(name):
    return re.search(rf"^{name}\(\) \{{\n.*?^\}}", UPDATER.read_text(), re.M | re.S)[0]


@pytest.fixture
def runner(tmp_path):
    home = tmp_path / "runner"
    repo, venv = home / "repo", home / "venv"
    (venv / "bin").mkdir(parents=True)
    (repo / "infra/docling-runner/macos").mkdir(parents=True)
    (repo / "docling_pipeline").mkdir()
    (repo / "docling_pipeline/ocr.py").touch()
    shutil.copy2(LAUNCHER, repo / "infra/docling-runner/macos/run-runner.sh")
    (repo / "requirements.txt").write_text("onnxruntime==1.32.0\n")
    (home / "runner.env").write_text(
        f'HF_HOME="{home}/configured-cache"\nDOCLING_OCR_PROFILE=rapidocr-v5-latin\n'
    )
    state = home / "state.json"
    state.write_text(json.dumps({"onnx": False, "calls": []}))
    python = venv / "bin/python"
    python.write_text(
        f"#!{sys.executable}\n"
        + """
import json, os, sys
from pathlib import Path
p=Path(os.environ['FAKE_STATE']);s=json.loads(p.read_text());a=sys.argv[1:]
s['calls'].append({'args':a,'cache':os.getenv('HF_HOME'),'profile':os.getenv('DOCLING_OCR_PROFILE')})
rc=0
if a[:3]==['-m','pip','show']:rc=0 if s['onnx'] else 1
elif a[:3]==['-m','pip','install']:
    text=Path(a[a.index('-r')+1]).read_text()
    if 'onnxruntime' in text:s['onnx']=True
elif a[:3]==['-m','pip','uninstall']:s['onnx']=False
elif a[:2]==['-m','docling_pipeline.prepare_ocr'] and os.getenv('FAIL_OCR')=='1':rc=17
p.write_text(json.dumps(s));sys.exit(rc)
"""
    )
    python.chmod(0o755)
    (venv / "bin/python3").symlink_to(python)
    env = dict(
        os.environ,
        RUNNER_HOME=str(home),
        REPO=str(repo),
        VENV=str(venv),
        ONNX_ADICIONADO=str(home / ".onnx-added"),
        PATCHES="patch.py",
        FAKE_STATE=str(state),
    )
    return home, repo, state, env


def run_function(name, env, *, check=True):
    code = "set -euo pipefail\nlog() { :; }\n" + function(name) + f"\n{name}\n"
    return subprocess.run(
        ["/bin/bash", "-c", code], env=env, capture_output=True, text=True, check=check
    )


def test_return_to_main_removes_only_onnx_introduced_by_the_updater(runner):
    home, repo, state, env = runner
    run_function("instalar_dependencias", env)
    assert json.loads(state.read_text())["onnx"]
    assert (home / ".onnx-added").exists()
    (repo / "requirements.txt").write_text("rapidocr==3.8.1\n")
    run_function("instalar_dependencias", env)
    assert not json.loads(state.read_text())["onnx"]
    assert not (home / ".onnx-added").exists()


def test_preexisting_onnx_is_not_uninstalled(runner):
    home, repo, state, env = runner
    state.write_text(json.dumps({"onnx": True, "calls": []}))
    run_function("instalar_dependencias", env)
    assert not (home / ".onnx-added").exists()
    (repo / "requirements.txt").write_text("rapidocr==3.8.1\n")
    run_function("instalar_dependencias", env)
    assert json.loads(state.read_text())["onnx"]


def test_validation_uses_service_configuration_and_download_cache(runner):
    home, _, state, env = runner
    # The updater intentionally clears the inherited environment. The fake
    # interpreter still needs its state file after the real runner.env is read.
    with (home / "runner.env").open("a") as stream:
        stream.write(f'FAKE_STATE="{state}"\n')
    run_function("validar", env)
    calls = json.loads(state.read_text())["calls"]
    assert calls[-1]["args"] == ["-m", "docling_pipeline.prepare_ocr"]
    assert calls[-1]["cache"] == str(home / "configured-cache")
    assert calls[-1]["profile"] == "rapidocr-v5-latin"
    assert not any(c["args"] == ["-m", "docling_runtime.server"] for c in calls)


def test_failed_ocr_validation_aborts_before_server_start(runner):
    home, _, state, env = runner
    with (home / "runner.env").open("a") as stream:
        stream.write(f'FAKE_STATE="{state}"\nFAIL_OCR=1\n')
    result = run_function("validar", env, check=False)
    assert result.returncode == 17
    assert json.loads(state.read_text())["calls"][-1]["args"] == [
        "-m",
        "docling_pipeline.prepare_ocr",
    ]


def test_validating_old_main_does_not_call_its_launcher_with_validate(runner):
    _, repo, state, env = runner
    (repo / "docling_pipeline/ocr.py").unlink()
    # The old validation environment doesn't read runner.env; fake Python
    # therefore receives state via a tiny wrapper rather than environment.
    python = Path(env["VENV"]) / "bin/python"
    python.write_text(python.read_text().replace("os.environ['FAKE_STATE']", repr(str(state))))
    run_function("validar", env)
    calls = json.loads(state.read_text())["calls"]
    assert calls[-1]["args"] == ["-c", "import docling_runtime.server"]
    assert not any(c["args"] == ["-m", "docling_pipeline.prepare_ocr"] for c in calls)
