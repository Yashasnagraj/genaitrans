"""
Quick test of all transitions with very short duration for fast testing
"""

import os
import sys
from video_editor import create_transition_clip
try:
    from moviepy import VideoFileClip, concatenate_videoclips
except ImportError:
    from moviepy.editor import VideoFileClip, concatenate_videoclips
import numpy as np

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Input videos
VIDEO_1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
VIDEO_2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\zoom_test.mp4"

# Alternative if zoom_test doesn't exist
if not os.path.exists(VIDEO_2):
    VIDEO_2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\flash_test.mp4"

# Output directory
OUTPUT_DIR = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\gen_ai_output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# All transitions to test
ALL_TRANSITIONS = [
    # Original transitions
    "WhipPanLR", "WhipPanRL", "WhipPanTB", "WhipPanBT",
    "Flash", "FlashExposure", "StrobeFlash", "ColoredFlash",
    "SwipeLR", "SwipeRL", "SwipeTB", "SwipeBT",
    "DiagonalSwipe", "CurtainSwipe", "IrisSwipe",
    "ZoomIn", "ZoomOut", "ZoomRotate", "DollyZoom", "CrashZoom", "LensZoom",
    "EdgeGlitch", "Datamosh", "ScanLines", "DigitalCorruption",
    "Spin", "BarrelRoll", "MultiAxisSpin", "SpiralSpin", "TurbulentSpin",
    "DirectionalBlur", "RadialBlur", "BoxBlur", "GaussianBlur",
    "TiltShiftBlur", "LensBlur", "SpiralBlur",

    # AI transitions
    "DepthPeel", "DepthWarp", "DepthParallax",
    "AISeamlessBlend", "AIMorph", "AIStyleTransfer",
    "AIZoomSuperRes", "AIZoomDepthAware",
    "AIBlurDepth", "AIBlurMotion"
]

def quick_test_transition(clip_a, clip_b, transition_name, duration=0.5):
    """Quick test of a single transition - just creates the transition clip"""
    try:
        # Create transition clip
        trans_clip = create_transition_clip(clip_a, clip_b, transition_name, duration)
        return True, trans_clip
    except Exception as e:
        return False, str(e)[:50]

def main():
    print("="*60)
    print("QUICK TEST OF ALL TRANSITIONS")
    print("="*60)

    # Check videos
    if not os.path.exists(VIDEO_1) or not os.path.exists(VIDEO_2):
        print("[ERROR] Videos not found")
        return

    print(f"Video 1: {os.path.basename(VIDEO_1)}")
    print(f"Video 2: {os.path.basename(VIDEO_2)}")
    print(f"Total transitions to test: {len(ALL_TRANSITIONS)}")
    print(f"Output dir: {OUTPUT_DIR}\n")

    # Load video clips once
    print("Loading video clips...")
    try:
        clip1 = VideoFileClip(VIDEO_1)
        clip2 = VideoFileClip(VIDEO_2)

        # Use only first few seconds for testing
        test_duration = 2.0  # seconds of each clip
        trans_duration = 0.5  # transition duration

        # Trim clips
        clip1 = clip1.subclipped(0, min(test_duration, clip1.duration))
        clip2 = clip2.subclipped(0, min(test_duration, clip2.duration))

        print(f"Clips loaded: {clip1.duration:.1f}s and {clip2.duration:.1f}s")

    except Exception as e:
        print(f"[ERROR] Failed to load videos: {e}")
        return

    # Test each transition
    results = {
        "success": [],
        "failed": []
    }

    print("\nTesting transitions...")
    print("-" * 40)

    successful_clips = []

    for i, trans_name in enumerate(ALL_TRANSITIONS, 1):
        print(f"[{i:2d}/{len(ALL_TRANSITIONS)}] {trans_name:20s}", end=" ... ")

        success, result = quick_test_transition(clip1, clip2, trans_name, trans_duration)

        if success:
            print("[OK]")
            results["success"].append(trans_name)
            successful_clips.append((trans_name, result))
        else:
            print(f"[FAIL] {result}")
            results["failed"].append((trans_name, result))

    # Create a combined showcase video with successful transitions
    if successful_clips:
        print("\n" + "-" * 40)
        print("Creating showcase video with successful transitions...")

        try:
            # Take first 5 successful transitions for showcase
            showcase_clips = []
            for name, clip in successful_clips[:5]:
                # Add a short segment of original clip before transition
                showcase_clips.append(clip1.subclipped(0, 0.5))
                showcase_clips.append(clip)

            # Add final clip
            showcase_clips.append(clip2.subclipped(0, 0.5))

            # Concatenate all
            showcase = concatenate_videoclips(showcase_clips, method="compose")

            # Write showcase
            showcase_path = os.path.join(OUTPUT_DIR, "quick_showcase.mp4")
            showcase.write_videofile(
                showcase_path,
                codec="libx264",
                preset="ultrafast",
                fps=24,
                audio_codec="aac"
            )

            print(f"[OK] Showcase saved to: quick_showcase.mp4")

            # Clean up
            showcase.close()

        except Exception as e:
            print(f"[ERROR] Failed to create showcase: {e}")

    # Clean up clips
    clip1.close()
    clip2.close()

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total tested: {len(ALL_TRANSITIONS)}")
    print(f"Successful: {len(results['success'])}")
    print(f"Failed: {len(results['failed'])}")

    if results["success"]:
        print(f"\nWorking transitions ({len(results['success'])}):")
        for trans in results["success"][:10]:  # Show first 10
            print(f"  - {trans}")
        if len(results["success"]) > 10:
            print(f"  ... and {len(results['success']) - 10} more")

    if results["failed"]:
        print(f"\nFailed transitions ({len(results['failed'])}):")
        for trans, error in results["failed"][:5]:  # Show first 5
            print(f"  - {trans}: {error}")
        if len(results["failed"]) > 5:
            print(f"  ... and {len(results['failed']) - 5} more")

    print("\n" + "="*60)

if __name__ == "__main__":
    main()