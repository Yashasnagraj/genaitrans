package com.example;

import java.awt.AlphaComposite;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

public class ZoomTransition {

    // --- CONFIGURATION ---
    private static final String INPUT_VIDEO_1 = "video3.mp4";
    private static final String INPUT_VIDEO_2 = "video2.mp4";
    private static final String OUTPUT_VIDEO = "output_paced_zoom_blur.mp4";

    private static final double TRANSITION_DURATION = 1.0; 
    private static final float MAX_SCALE = 4.0f; 

    // --- NEW: ENHANCED PACE AND BLUR CONTROLS ---

    /**
     * MODIFIED: Controls the "pace" of the zoom. This is the key to the effect.
     * Lower values (e.g., 2.0-3.0) create a longer, more noticeable acceleration phase.
     * Higher values (e.g., 5.0+) create a very sharp, dramatic "whip" effect.
     * A value of 3.0 (Cubic) provides a great, clearly visible pace.
     */
    private static final double EASING_POWER = 3.0;

    /**
     * MODIFIED: Increased to make the blur more prominent during high-velocity moments.
     * This visually reinforces the feeling of speed.
     */
    private static final float MOTION_BLUR_INTENSITY = 60.0f;
    
    /**
     * MODIFIED: Increased layers for a smoother, higher-quality radial blur trail.
     * This prevents the blur from looking like a series of distinct "echoes".
     */
    private static final int RADIAL_BLUR_LAYERS = 15;

    public static void main(String[] args) throws Exception {
        FFmpegLogCallback.set();

        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);
        
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        grabber1.stop();
        grabber1.start();
        
        grabber2.start();
        
        int outputAudioChannels;
        int outputSampleRate;
        if (grabber1.getAudioChannels() > 0) {
            outputAudioChannels = grabber1.getAudioChannels();
            outputSampleRate = grabber1.getSampleRate();
        } else if (grabber2.getAudioChannels() > 0) {
            outputAudioChannels = grabber2.getAudioChannels();
            outputSampleRate = grabber2.getSampleRate();
        } else {
            outputAudioChannels = 0;
            outputSampleRate = 0;
        }

        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            grabber1.getImageWidth(),
            grabber1.getImageHeight(),
            outputAudioChannels
        );
        double frameRate = grabber1.getFrameRate();
        recorder.setFrameRate(frameRate);
        recorder.setVideoCodec(avcodec.AV_CODEC_ID_H264);
        recorder.setPixelFormat(avutil.AV_PIX_FMT_YUV420P);
        recorder.setVideoOption("crf", "18");
        recorder.setVideoOption("preset", "fast");

        if (outputAudioChannels > 0) {
            recorder.setAudioCodec(avcodec.AV_CODEC_ID_AAC);
            recorder.setSampleRate(outputSampleRate);
        }

        recorder.start();

        Java2DFrameConverter converter = new Java2DFrameConverter();

        int totalTransitionFrames = (int) Math.round(TRANSITION_DURATION * frameRate);
        if (totalTransitionFrames % 2 != 0) totalTransitionFrames++;
        int halfTransitionFrames = totalTransitionFrames / 2;

        long framesToPlayCleanly = totalFramesInClip1 - halfTransitionFrames;

        if (framesToPlayCleanly < 0) {
            System.err.println("Error: Video 1 is shorter than the transition duration!");
            recorder.close(); grabber1.close(); grabber2.close();
            return;
        }

        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            recorder.record(grabber1.grab());
        }

        System.out.println("Part 2: Performing zoom transition with pronounced pace...");
        Frame lastGoodFrame = null;

        // --- ZOOM IN (ACCELERATION) ---
        System.out.println("-> Accelerating zoom...");
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber1.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            double localProgress = (double) i / (halfTransitionFrames - 1);
            processTransitionFrame(sourceFrame, localProgress, true, converter, recorder);
            if (sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        lastGoodFrame = null;
        // --- ZOOM OUT (DECELERATION) ---
        System.out.println("-> Decelerating zoom...");
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber2.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            double localProgress = (double) i / (halfTransitionFrames - 1);
            processTransitionFrame(sourceFrame, localProgress, false, converter, recorder);
            if (sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        System.out.println("Part 3: Playing final clip...");
        while ((lastGoodFrame = grabber2.grab()) != null) {
            recorder.record(lastGoodFrame);
        }

        System.out.println("Finalizing video...");
        recorder.close();
        grabber1.close();
        grabber2.close();
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }
    
    // --- Renamed for clarity ---
    private static double easeInPower(double t) { return Math.pow(t, EASING_POWER); }
    private static double easeOutPower(double t) { return 1 - Math.pow(1 - t, EASING_POWER); }
    
    /**
     * Calculates the derivative of the easing function, representing velocity.
     * This value drives the intensity of the motion blur.
     */
    private static double getEaseInDerivative(double t) {
        if (t < 0) t = 0;
        if (t > 1) t = 1;
        // The derivative of t^p is p*t^(p-1)
        return EASING_POWER * Math.pow(t, EASING_POWER - 1);
    }

    private static void processTransitionFrame(Frame sourceFrame, double localProgress, boolean isZoomIn, Java2DFrameConverter converter, FFmpegFrameRecorder recorder) throws Exception {
        if (sourceFrame.image == null) {
            if (sourceFrame.samples != null && recorder.getAudioChannels() > 0) recorder.recordSamples(sourceFrame.samples);
            return;
        }

        BufferedImage sourceImage = converter.convert(sourceFrame);
        if (sourceImage == null) return;

        double scale;
        double velocity;

        if (isZoomIn) {
            // --- ACCELERATION ---
            // The zoom starts slow and speeds up.
            double easedProgress = easeInPower(localProgress);
            scale = 1.0 + (easedProgress * (MAX_SCALE - 1.0));
            // Velocity starts at 0 and increases towards its peak.
            velocity = getEaseInDerivative(localProgress);
        } else {
            // --- DECELERATION ---
            // The zoom starts fast and slows down.
            double easedProgress = easeOutPower(localProgress);
            scale = MAX_SCALE - (easedProgress * (MAX_SCALE - 1.0));
            // Velocity starts at its peak and decreases towards 0.
            // We use (1-t) to effectively "play the velocity curve in reverse".
            velocity = getEaseInDerivative(1.0 - localProgress);
        }

        BufferedImage finalImage = new BufferedImage(sourceImage.getWidth(), sourceImage.getHeight(), sourceImage.getType());
        Graphics2D g2d = finalImage.createGraphics();
        g2d.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);

        float blurAmount = (float) (velocity * MOTION_BLUR_INTENSITY);
        
        if (blurAmount > 1.0f) {
            applyRadialZoomMotionBlur(g2d, sourceImage, scale, blurAmount);
        }

        int scaledWidth = (int) (sourceImage.getWidth() * scale);
        int scaledHeight = (int) (sourceImage.getHeight() * scale);
        int x = (sourceImage.getWidth() - scaledWidth) / 2;
        int y = (sourceImage.getHeight() - scaledHeight) / 2;
        g2d.drawImage(sourceImage, x, y, scaledWidth, scaledHeight, null);
        
        g2d.dispose();

        Frame outputFrame = converter.convert(finalImage);
        if (sourceFrame.samples != null) outputFrame.samples = sourceFrame.samples;
        recorder.record(outputFrame);
    }

    /**
     * MODIFIED METHOD: Applies a smoother, more intense radial zoom motion blur.
     */
    private static void applyRadialZoomMotionBlur(Graphics2D g2d, BufferedImage sourceImage, double baseScale, float blurAmount) {
        int width = sourceImage.getWidth();
        int height = sourceImage.getHeight();
        
        float maxBlurSpread = 0.30f; 
        float spreadFactor = Math.min(1.0f, blurAmount / MOTION_BLUR_INTENSITY);

        for (int i = 0; i < RADIAL_BLUR_LAYERS; i++) {
            float layerProgress = (float) i / (RADIAL_BLUR_LAYERS - 1);
            
            // MODIFIED: Alpha calculation is tweaked to make the blur more "solid" and visible.
            float alpha = (0.15f * spreadFactor) * (1.0f - layerProgress);
            g2d.setComposite(AlphaComposite.getInstance(AlphaComposite.SRC_OVER, alpha));
            
            double layerScale = baseScale + (layerProgress * maxBlurSpread * spreadFactor);
            
            int scaledWidth = (int) (width * layerScale);
            int scaledHeight = (int) (height * layerScale);
            int x = (width - scaledWidth) / 2;
            int y = (height - scaledHeight) / 2;
            
            g2d.drawImage(sourceImage, x, y, scaledWidth, scaledHeight, null);
        }
        
        g2d.setComposite(AlphaComposite.SrcOver);
    }
}