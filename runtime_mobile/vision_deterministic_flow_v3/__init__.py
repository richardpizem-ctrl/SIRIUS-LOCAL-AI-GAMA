"""
vision_deterministic_flow_v3
----------------------------
Deterministic Vision Flow module for SIRIUS Mobile Runtime 3.3.0.

Responsibilities:
- Provide a fully deterministic processing pipeline for vision tasks
- Enforce strict, predictable execution order
- Integrate with Vision Engine and Runtime Core
- Avoid nondeterministic operations (no randomness, no async drift)
- Support Self‑Repair Layer 4.4

This package is fully deterministic:
- No dynamic imports
- No reflection
- No eval/exec
"""

# Export only implementations that exist in this package. The old initializer
# named VisionRouter/VisionSanitizer/VisionFlow, whose modules were never present.
from .vision_flow_detect import VisionFlowDetect
from .vision_flow_fallback import VisionFlowFallback
from .vision_flow_homework import VisionFlowHomework
from .vision_flow_ocr import VisionFlowOCR
from .vision_flow_scene import VisionFlowScene

__all__ = [
    "VisionFlowDetect", "VisionFlowFallback", "VisionFlowHomework",
    "VisionFlowOCR", "VisionFlowScene",
]
