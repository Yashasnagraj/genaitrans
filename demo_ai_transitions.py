"""
Demo Script for AI-Powered Video Transitions
Showcases all the new Gen AI transition capabilities
"""

import os
import sys
from video_editor import stitch_videos, preview_transition, apply_single_transition

# Example video files (update these paths to your actual video files)
VIDEO_1 = "videos/clip1.mp4"
VIDEO_2 = "videos/clip2.mp4"
VIDEO_3 = "videos/clip3.mp4"
OUTPUT_DIR = "output_ai"

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)


def demo_depth_transitions():
    """Demo depth-based transitions"""
    print("\n" + "="*50)
    print("DEPTH-BASED TRANSITIONS")
    print("="*50)

    transitions = [
        ("DepthPeel", "Depth-based peeling effect"),
        ("DepthWarp", "3D perspective warp"),
        ("DepthParallax", "Multi-layer parallax")
    ]

    for trans_name, description in transitions:
        print(f"\n{trans_name}: {description}")
        output_file = os.path.join(OUTPUT_DIR, f"depth_{trans_name.lower()}.mp4")

        try:
            apply_single_transition(
                VIDEO_1, VIDEO_2,
                output_file,
                transition=trans_name,
                duration=1.5
            )
            print(f"✓ Created: {output_file}")
        except Exception as e:
            print(f"✗ Error: {e}")


def demo_ai_seamless_blend():
    """Demo AI seamless blend transitions"""
    print("\n" + "="*50)
    print("AI SEAMLESS BLEND TRANSITIONS")
    print("="*50)

    transitions = [
        ("AISeamlessBlend", {"model_type": "optical_flow"}, "Optical flow blending"),
        ("AIMorph", {"morph_type": "face"}, "Face morphing"),
        ("AIStyleTransfer", {"style": "artistic"}, "Artistic style transfer")
    ]

    for trans_name, params, description in transitions:
        print(f"\n{trans_name}: {description}")
        output_file = os.path.join(OUTPUT_DIR, f"ai_{trans_name.lower()}.mp4")

        try:
            # For transitions with parameters, we need to pass them
            if params:
                # Note: This would require modifying apply_single_transition
                # to accept additional parameters
                stitch_videos(
                    [VIDEO_1, VIDEO_2],
                    [trans_name],
                    output_file,
                    trans_duration=2.0,
                    **params
                )
            else:
                apply_single_transition(
                    VIDEO_1, VIDEO_2,
                    output_file,
                    transition=trans_name,
                    duration=2.0
                )
            print(f"✓ Created: {output_file}")
        except Exception as e:
            print(f"✗ Error: {e}")


def demo_ai_enhanced_zoom():
    """Demo AI-enhanced zoom transitions"""
    print("\n" + "="*50)
    print("AI-ENHANCED ZOOM TRANSITIONS")
    print("="*50)

    transitions = [
        ("AIZoomSuperRes", "Super-resolution zoom"),
        ("AIZoomDepthAware", "Depth-aware zoom with parallax")
    ]

    for trans_name, description in transitions:
        print(f"\n{trans_name}: {description}")
        output_file = os.path.join(OUTPUT_DIR, f"ai_zoom_{trans_name.lower()}.mp4")

        try:
            apply_single_transition(
                VIDEO_1, VIDEO_2,
                output_file,
                transition=trans_name,
                duration=1.5
            )
            print(f"✓ Created: {output_file}")
        except Exception as e:
            print(f"✗ Error: {e}")


def demo_ai_enhanced_blur():
    """Demo AI-enhanced blur transitions"""
    print("\n" + "="*50)
    print("AI-ENHANCED BLUR TRANSITIONS")
    print("="*50)

    transitions = [
        ("AIBlurDepth", "Depth-based variable blur"),
        ("AIBlurMotion", "Motion-predicted blur")
    ]

    for trans_name, description in transitions:
        print(f"\n{trans_name}: {description}")
        output_file = os.path.join(OUTPUT_DIR, f"ai_blur_{trans_name.lower()}.mp4")

        try:
            apply_single_transition(
                VIDEO_1, VIDEO_2,
                output_file,
                transition=trans_name,
                duration=1.2
            )
            print(f"✓ Created: {output_file}")
        except Exception as e:
            print(f"✗ Error: {e}")


def demo_combined_ai_transitions():
    """Demo combining multiple AI transitions in a sequence"""
    print("\n" + "="*50)
    print("COMBINED AI TRANSITION SEQUENCE")
    print("="*50)

    if os.path.exists(VIDEO_3):
        videos = [VIDEO_1, VIDEO_2, VIDEO_3]
        transitions = ["DepthPeel", "AISeamlessBlend"]
        description = "Multiple AI transitions in sequence"
    else:
        videos = [VIDEO_1, VIDEO_2]
        transitions = ["AISeamlessBlend"]
        description = "Single AI transition"

    output_file = os.path.join(OUTPUT_DIR, "ai_combined_sequence.mp4")

    try:
        print(f"\n{description}")
        print(f"Videos: {len(videos)}")
        print(f"Transitions: {', '.join(transitions)}")

        stitch_videos(
            videos,
            transitions,
            output_file,
            trans_duration=1.5,
            codec="libx264",
            crf=18
        )
        print(f"✓ Created: {output_file}")
    except Exception as e:
        print(f"✗ Error: {e}")


def demo_preview_transitions():
    """Generate quick previews of AI transitions"""
    print("\n" + "="*50)
    print("AI TRANSITION PREVIEWS")
    print("="*50)

    preview_transitions = [
        "DepthPeel",
        "AISeamlessBlend",
        "AIZoomSuperRes",
        "AIBlurDepth"
    ]

    for trans_name in preview_transitions:
        print(f"\nGenerating preview for: {trans_name}")
        preview_file = os.path.join(OUTPUT_DIR, f"preview_{trans_name.lower()}.mp4")

        try:
            preview_transition(
                VIDEO_1, VIDEO_2,
                trans_name,
                duration=1.5,
                preview_file=preview_file
            )
            print(f"✓ Preview saved: {preview_file}")
        except Exception as e:
            print(f"✗ Error: {e}")


def check_dependencies():
    """Check if AI dependencies are installed"""
    print("\n" + "="*50)
    print("CHECKING AI DEPENDENCIES")
    print("="*50)

    dependencies = {
        "torch": "PyTorch (for deep learning)",
        "diffusers": "Diffusers (for diffusion models)",
        "cv2": "OpenCV (for computer vision)",
        "transformers": "Transformers (for AI models)"
    }

    missing = []
    for module, description in dependencies.items():
        try:
            __import__(module)
            print(f"✓ {description}: Installed")
        except ImportError:
            print(f"✗ {description}: Not installed")
            missing.append(module)

    if missing:
        print("\n⚠ Missing dependencies. Install with:")
        print(f"pip install -r requirements_ai.txt")
        return False
    return True


def main():
    """Main demo function"""
    print("\n" + "="*60)
    print("GEN AI VIDEO TRANSITIONS DEMO")
    print("="*60)

    # Check for required files
    if not os.path.exists(VIDEO_1) or not os.path.exists(VIDEO_2):
        print("\n⚠ Please update VIDEO_1 and VIDEO_2 paths in this script")
        print(f"  Current paths:")
        print(f"  VIDEO_1: {VIDEO_1}")
        print(f"  VIDEO_2: {VIDEO_2}")
        print("\n  Create a 'videos' folder and add your test videos,")
        print("  or update the paths to point to your existing videos.")
        return

    # Check dependencies
    if not check_dependencies():
        print("\n⚠ Some AI features may not work without all dependencies.")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            return

    # Run demos
    print("\nSelect demo to run:")
    print("1. Depth-based transitions")
    print("2. AI seamless blend transitions")
    print("3. AI-enhanced zoom transitions")
    print("4. AI-enhanced blur transitions")
    print("5. Combined AI transitions")
    print("6. Preview all transitions")
    print("7. Run all demos")
    print("0. Exit")

    while True:
        choice = input("\nEnter choice (0-7): ")

        if choice == '1':
            demo_depth_transitions()
        elif choice == '2':
            demo_ai_seamless_blend()
        elif choice == '3':
            demo_ai_enhanced_zoom()
        elif choice == '4':
            demo_ai_enhanced_blur()
        elif choice == '5':
            demo_combined_ai_transitions()
        elif choice == '6':
            demo_preview_transitions()
        elif choice == '7':
            demo_depth_transitions()
            demo_ai_seamless_blend()
            demo_ai_enhanced_zoom()
            demo_ai_enhanced_blur()
            demo_combined_ai_transitions()
            demo_preview_transitions()
            break
        elif choice == '0':
            break
        else:
            print("Invalid choice. Please try again.")

    print("\n" + "="*60)
    print("Demo complete! Check the output folder for results.")
    print(f"Output directory: {os.path.abspath(OUTPUT_DIR)}")
    print("="*60)


if __name__ == "__main__":
    main()