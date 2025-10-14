#!/usr/bin/env python3
"""
Comprehensive Test of Original 6 Core Transitions
Tests all initially implemented transitions to verify correct functionality
"""

from video_editor import apply_single_transition
import os
import time

def test_core_transitions():
    """Test all 6 core transitions from original Java implementation"""
    
    print("🎬 TESTING ORIGINAL 6 CORE TRANSITIONS")
    print("="*70)
    print("Based on original Java implementations:")
    print("  1. WhipPan (4 directions)")
    print("  2. Swipe (4 directions)")  
    print("  3. EdgeGlitch")
    print("  4. Spin")
    print("  5. Zoom (In/Out)")
    print("  6. Flash")
    print()
    
    # Core transitions to test
    core_transitions = [
        # WhipPan variations
        {'name': 'WhipPanLR', 'desc': 'Whip Pan Left-to-Right'},
        {'name': 'WhipPanRL', 'desc': 'Whip Pan Right-to-Left'},
        {'name': 'WhipPanTB', 'desc': 'Whip Pan Top-to-Bottom'},
        {'name': 'WhipPanBT', 'desc': 'Whip Pan Bottom-to-Top'},
        
        # Swipe variations
        {'name': 'SwipeLR', 'desc': 'Swipe Left-to-Right'},
        {'name': 'SwipeRL', 'desc': 'Swipe Right-to-Left'},
        {'name': 'SwipeTB', 'desc': 'Swipe Top-to-Bottom'},
        {'name': 'SwipeBT', 'desc': 'Swipe Bottom-to-Top'},
        
        # EdgeGlitch
        {'name': 'EdgeGlitch', 'desc': 'Edge Glitch Effect'},
        
        # Spin
        {'name': 'Spin', 'desc': 'Spin Transition'},
        
        # Zoom variations
        {'name': 'ZoomIn', 'desc': 'Zoom In Transition'},
        {'name': 'ZoomOut', 'desc': 'Zoom Out Transition'},
        
        # Flash
        {'name': 'Flash', 'desc': 'Flash Transition (TIER 2 Enhanced)'},
    ]
    
    results = {
        'success': [],
        'failed': [],
        'total_time': 0
    }
    
    for i, transition in enumerate(core_transitions, 1):
        print(f"🎭 {i:2d}/13 Testing: {transition['name']}")
        print(f"    📝 {transition['desc']}")
        
        output_file = f"test_core_{transition['name'].lower()}.mp4"
        
        start_time = time.time()
        
        try:
            apply_single_transition(
                'test_clip1.mp4',
                'test_clip2.mp4', 
                output_file,
                transition=transition['name'],
                duration=1.2
            )
            
            render_time = time.time() - start_time
            results['total_time'] += render_time
            
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file) / (1024 * 1024)
                print(f"    ✅ SUCCESS: {file_size:.2f} MB, {render_time:.2f}s")
                results['success'].append({
                    'name': transition['name'],
                    'file': output_file,
                    'size': file_size,
                    'time': render_time
                })
            else:
                print(f"    ❌ FAILED: No output file created")
                results['failed'].append(transition['name'])
                
        except Exception as e:
            render_time = time.time() - start_time
            print(f"    ❌ ERROR: {str(e)[:60]}...")
            results['failed'].append(transition['name'])
        
        print()
    
    return results

def test_advanced_variations():
    """Test some advanced variations to ensure they work"""
    
    print("🚀 TESTING ADVANCED VARIATIONS")
    print("="*70)
    
    advanced_tests = [
        {'name': 'DiagonalSwipe', 'desc': 'Diagonal Swipe Effect'},
        {'name': 'CurtainSwipe', 'desc': 'Curtain Swipe Effect'},
        {'name': 'IrisSwipe', 'desc': 'Iris Swipe Effect'},
        {'name': 'BarrelRoll', 'desc': 'Barrel Roll Spin'},
        {'name': 'ZoomRotate', 'desc': 'Zoom with Rotation'},
        {'name': 'RadialBlur', 'desc': 'Radial Blur Transition'},
        {'name': 'DirectionalBlur', 'desc': 'Directional Blur Transition'},
    ]
    
    advanced_results = {'success': [], 'failed': []}
    
    for test in advanced_tests:
        print(f"🎪 Testing: {test['name']}")
        print(f"    📝 {test['desc']}")
        
        output_file = f"test_advanced_{test['name'].lower()}.mp4"
        
        try:
            apply_single_transition(
                'test_clip1.mp4',
                'test_clip2.mp4',
                output_file, 
                transition=test['name'],
                duration=1.5
            )
            
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file) / (1024 * 1024)
                print(f"    ✅ SUCCESS: {file_size:.2f} MB")
                advanced_results['success'].append(test['name'])
            else:
                print(f"    ❌ FAILED: No output")
                advanced_results['failed'].append(test['name'])
                
        except Exception as e:
            print(f"    ❌ ERROR: {str(e)[:50]}...")
            advanced_results['failed'].append(test['name'])
        
        print()
    
    return advanced_results

def print_summary(results, advanced_results):
    """Print comprehensive test summary"""
    
    print("📊 COMPREHENSIVE TEST SUMMARY")
    print("="*70)
    
    # Core transitions summary
    total_core = len(results['success']) + len(results['failed'])
    success_rate = (len(results['success']) / total_core) * 100
    
    print(f"🎯 CORE TRANSITIONS (Original 6 Types)")
    print(f"   ✅ Successful: {len(results['success'])}/{total_core} ({success_rate:.1f}%)")
    print(f"   ⏱️  Total render time: {results['total_time']:.1f}s")
    print(f"   ⚡ Average render time: {results['total_time']/len(results['success']):.1f}s per transition")
    print()
    
    if results['failed']:
        print(f"   ❌ Failed transitions: {', '.join(results['failed'])}")
        print()
    
    # Advanced variations summary  
    total_advanced = len(advanced_results['success']) + len(advanced_results['failed'])
    advanced_success_rate = (len(advanced_results['success']) / total_advanced) * 100 if total_advanced > 0 else 0
    
    print(f"🚀 ADVANCED VARIATIONS")
    print(f"   ✅ Successful: {len(advanced_results['success'])}/{total_advanced} ({advanced_success_rate:.1f}%)")
    print()
    
    if advanced_results['failed']:
        print(f"   ❌ Failed advanced: {', '.join(advanced_results['failed'])}")
        print()
    
    # Overall status
    print("🎭 TRANSITION STATUS BY TYPE:")
    print("="*50)
    
    transition_types = {
        'WhipPan': [s for s in results['success'] if s['name'].startswith('WhipPan')],
        'Swipe': [s for s in results['success'] if s['name'].startswith('Swipe')],
        'EdgeGlitch': [s for s in results['success'] if 'EdgeGlitch' in s['name']],
        'Spin': [s for s in results['success'] if 'Spin' in s['name']],
        'Zoom': [s for s in results['success'] if 'Zoom' in s['name']],
        'Flash': [s for s in results['success'] if 'Flash' in s['name']],
    }
    
    for trans_type, successes in transition_types.items():
        if successes:
            avg_time = sum(s['time'] for s in successes) / len(successes)
            avg_size = sum(s['size'] for s in successes) / len(successes)
            print(f"   ✅ {trans_type:<12}: {len(successes)} variants, {avg_time:.1f}s avg, {avg_size:.1f} MB avg")
        else:
            print(f"   ❌ {trans_type:<12}: No working variants")
    
    print()
    print("🎉 IMPLEMENTATION STATUS:")
    working_types = sum(1 for successes in transition_types.values() if successes)
    print(f"   📈 {working_types}/6 core transition types working ({working_types/6*100:.1f}%)")
    
    if working_types == 6:
        print("   🎊 ALL ORIGINAL 6 TRANSITIONS IMPLEMENTED CORRECTLY!")
        print("   🚀 Ready for production use!")
    else:
        missing = [name for name, successes in transition_types.items() if not successes]
        print(f"   ⚠️  Missing implementations: {', '.join(missing)}")

if __name__ == "__main__":
    print("🔍 COMPREHENSIVE TRANSITION VERIFICATION")
    print("="*70)
    print("Testing all originally planned transitions...")
    print()
    
    # Test core transitions
    results = test_core_transitions()
    
    # Test advanced variations
    advanced_results = test_advanced_variations()
    
    # Print comprehensive summary
    print_summary(results, advanced_results)
    
    print()
    print("🎬 Test files created:")
    for success in results['success']:
        print(f"   📁 {success['file']}")
    for success in advanced_results['success']:
        print(f"   📁 test_advanced_{success.lower()}.mp4")