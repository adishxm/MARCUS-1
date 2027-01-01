"""MARCUS-1 P08 research controller internal package.

Strictly read-only foundation modules aligned with frozen SPEC-001 v1.0.0.
No import-time filesystem scans, network calls, package installs, or torch/CUDA.
"""

CONTROLLER_VERSION = "0.1.0"

__all__ = ["CONTROLLER_VERSION"]
