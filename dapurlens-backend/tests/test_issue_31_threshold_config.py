import os
import subprocess
import sys


BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_service_import(env_overrides=None):
    env = os.environ.copy()

    env.pop("VISION_MATCH_THRESHOLD", None)
    env.pop("VISION_UNCERTAIN_THRESHOLD", None)

    if env_overrides:
        env.update(env_overrides)

    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from app.modules.vision.service import "
                "MATCH_THRESHOLD, UNCERTAIN_THRESHOLD; "
                "print(MATCH_THRESHOLD); "
                "print(UNCERTAIN_THRESHOLD)"
            ),
        ],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


def test_default_threshold_values():
    result = run_service_import()

    assert result.returncode == 0
    assert result.stdout.splitlines() == ["0.6", "0.3"]


def test_threshold_values_can_be_configured_with_environment():
    result = run_service_import(
        {
            "VISION_MATCH_THRESHOLD": "0.9",
            "VISION_UNCERTAIN_THRESHOLD": "0.2",
        }
    )

    assert result.returncode == 0
    assert result.stdout.splitlines() == ["0.9", "0.2"]


def test_invalid_threshold_configuration_is_rejected():
    result = run_service_import(
        {
            "VISION_MATCH_THRESHOLD": "0.2",
            "VISION_UNCERTAIN_THRESHOLD": "0.3",
        }
    )

    assert result.returncode != 0
    assert "VISION thresholds harus memenuhi" in result.stderr
