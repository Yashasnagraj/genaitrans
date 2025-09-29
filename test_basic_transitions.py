"""
Basic test script to test a few transitions
"""

import os
import sys
from video_editor import apply_single_transition

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Input videos
VIDEO_1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
VIDEO_2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\zoom_test.mp4"

# Output directory
OUTPUT_DIR = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\gen_ai_output"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def test_transition(name, v1, v2):
    """Test a single transition"""
    output = os.path.join(OUTPUT_DIR, f"{name.lower()}_output.mp4")
    print(f"\nTesting {name}...")

    try:
        apply_single_transition(v1, v2, output, transition=name, duration=1.0)
        if os.path.exists(output):
            size = os.path.getsize(output) / (1024 * 1024)
            print(f"  [OK] Created {name} ({size:.2f} MB)")
            return True
        else:
            print(f"  [FAIL] No output created")
            return False
    except Exception as e:
        print(f"  [ERROR] {str(e)[:100]}")
        return False

def main():
    print("="*60)
    print("BASIC TRANSITION TESTS")
    print("="*60)

    # Check videos exist
    if not os.path.exists(VIDEO_1):
        print(f"[ERROR] Video 1 not found: {VIDEO_1}")
        return
    if not os.path.exists(VIDEO_2):
        print(f"[ERROR] Video 2 not found: {VIDEO_2}")
        return

    print(f"\nInput 1: {os.path.basename(VIDEO_1)}")
    print(f"Input 2: {os.path.basename(VIDEO_2)}")
    print(f"Output: {OUTPUT_DIR}")

    # Test a selection of transitions
    test_transitions = [
        # Original transitions (should work)
        "WhipPanLR",
        "Flash",
        "ZoomIn",
        "EdgeGlitch",
        "Spin",
        "DirectionalBlur",

        # New AI transitions (may need dependencies)
        "DepthPeel",
        "AISeamlessBlend",
        "AIZoomSuperRes",
        "AIBlurDepth"
    ]

    success_count = 0
    for trans in test_transitions:
        if test_transition(trans, VIDEO_1, VIDEO_2):
            success_count += 1

    print(f"\n{'='*60}")
    print(f"Results: {success_count}/{len(test_transitions)} successful")
    print(f"Output files in: {OUTPUT_DIR}")
    print("="*60)

if __name__ == "__main__":
    main()