# Advanced Free & Open-Source AI Video Production House Ecosystem

This blueprint maps the entire world-class open-source production pipeline integrated into **Cinema Video Studio**, incorporating the best architectural patterns from the top GitHub generative video repositories:

---

## 1. Top Open-Source Production House Repositories on GitHub

| Repository | GitHub Link | Role in Modern Production Stack | License |
|---|---|---|---|
| **Remotion** | [`remotion-dev/remotion`](https://github.com/remotion-dev/remotion) | Programmatic React & CSS video composition, timeline orchestration, dynamic subtitles & frame rendering | Remotion License / Company Free Tier |
| **MoneyPrinterTurbo** | [`harry0703/MoneyPrinterTurbo`](https://github.com/harry0703/MoneyPrinterTurbo) | Automated short-form video creation, multi-platform stock B-roll fetching (Pexels/Pixabay), and subtitle stitching | MIT |
| **ShortGPT** | [`RayVentura/ShortGPT`](https://github.com/RayVentura/ShortGPT) | Experimental framework for automated content creation, asset sourcing, voiceover synchronization, and vertical video editing | MIT |
| **Wan 2.1 / Wan 2.2** | [`Wan-Video/Wan2.1`](https://github.com/Wan-Video/Wan2.1) | State-of-the-art open-source text-to-video (T2V) & image-to-video (I2V) foundation models (1.3B, 14B, ComfyUI wrapper) | Apache-2.0 |
| **LTX-Video** | [`Lightricks/LTX-Video`](https://github.com/Lightricks/LTX-Video) | Real-time distilled video latent diffusion model optimized for fast consumer GPU & ZeroGPU inference | Open Community |
| **Open-Sora** | [`hpcaitech/Open-Sora`](https://github.com/hpcaitech/Open-Sora) | High-performance open-source video generation pipeline democratizing Sora-grade video production | Apache-2.0 |
| **ComfyUI** | [`Comfy-Org/ComfyUI`](https://github.com/Comfy-Org/ComfyUI) | Headless node-graph execution engine driving video diffusion workflows via API | GPL-3.0 |
| **Edge-TTS** | [`rany2/edge-tts`](https://github.com/rany2/edge-tts) | High-fidelity neural voice synthesis with word-level boundary timestamps (English, Hindi, Hinglish, etc.) | LGPL-3.0 |
| **WhisperX** | [`m-bain/whisperX`](https://github.com/m-bain/whisperX) | Word-level alignment, diarization, and phoneme-accurate subtitle timing | BSD-2-Clause |

---

## 2. Issues Solved & Upgraded Architecture

### A. Real Videos vs Static Still Photos
* **Problem**: Previously, when the remote AI video endpoints queued or failed, scenes fell back to still photos with 2D pan/zoom, leaving videos static and confusing.
* **Solution**:
  * Created `scripts/stock_video_engine.py` implementing a waterfall retrieval engine across **Pexels Video API**, **Pixabay Video API**, **Wikimedia Commons Video**, and **Internet Archive Open Movies**.
  * Automatically downloads, crops, and reformats genuine 1080p/4K cinematography video clips to match the exact scene aspect ratio (9:16 portrait or 16:9 landscape).
  * In fallback storyboard generation, default `mediaMode` is now set to `"video"` across all cinematic scenes rather than forcing 4 out of 6 scenes into `"image"`.

### B. Elimination of Random "Girl / Model" Portrait Hallucinations
* **Problem**: In previous iterations, abstract queries (e.g. "market strategy", "inflation", "growth") combined with keywords like "cinematography" or negative prompts containing `"NO random portrait"` caused image and video diffusion models (like Flux) to default to generic portraits of girls or women.
* **Solution**:
  * Added **Concrete Physical Subject Resolution** in `scripts/stock_video_engine.py`:
    * "market" $\rightarrow$ "stock exchange trading floor electronic ticker screen"
    * "algorithm" $\rightarrow$ "server rack blinking green and blue led lights datacenter"
    * "inflation" $\rightarrow$ "currency banknotes counting machine cash economy"
    * "gold / xauusd" $\rightarrow$ "pure gold bullion bars stacked in secure vault lighting"
    * "ai / technology" $\rightarrow$ "semiconductor silicon microchip glowing circuit traces"
  * Purged all `"handheld human activity"` and `"human environment"` tags from `scripts/creative_director.py` angle variants.
  * Replaced conflicting negative prompt strings with explicit positive cinematography directions: `"high-end documentary architectural and object photography, unoccupied scene, no humans, no portraits"`.

### C. Standardized Text Placement (Eliminating Erratic Layout Jumping)
* **Problem**: Titles and captions were jumping wildly from scene to scene—Scene 0 at the bottom, Scene 1 at the top, Scene 2 at the center, Scene 3 at the bottom—clashing with lower subtitles.
* **Solution**:
  * Rebuilt `src/components/SceneDirector.tsx` with a **Unified Safe-Zone Grid**:
    * **Upper-Third Safe Zone (`top: 11%` portrait / `8%` landscape)**: Dedicated anchor for all Kickers, Headlines, and Scene Titles. The title position remains rock-solid and stable throughout the video.
    * **Middle-Screen Visual Zone (`top: 30%` to `bottom: 22%`)**: Reserved for video footage, 3D globes, comparison cards, and charts without obstruction.
    * **Lower-Third Subtitle Zone (`bottom: 9%` portrait / `5%` landscape)**: Word-synced karaoke subtitles render with high contrast, background blur, and zero collision with titles or mobile UI overlays (TikTok/Reels).

---

## 3. Recommended Free API Keys to Supercharge Video Generation

To activate unlimited broadcast-quality real cinematography clips, add these free API keys to your environment or repository secrets:

1. **Pexels API Key** (Free 20,000 requests/month):
   * Sign up at [https://www.pexels.com/api/](https://www.pexels.com/api/)
   * Set: `export PEXELS_API_KEY="your_key"`
2. **Pixabay API Key** (Free 100 requests/minute):
   * Sign up at [https://pixabay.com/api/docs/](https://pixabay.com/api/docs/)
   * Set: `export PIXABAY_API_KEY="your_key"`
3. **Gemini API Key** (Free tier for scriptwriting & creative director):
   * Get free key at [https://aistudio.google.com/](https://aistudio.google.com/)
   * Set: `export GEMINI_API_KEY="your_key"`
4. **ComfyUI / Colab Wan2.1 Worker** (Optional GPU execution):
   * Run `notebooks/Kling_Class_GPU_Worker.ipynb` on Google Colab or Kaggle.
   * Set `COMFYUI_BASE_URL` to point to your GPU node.

---

## 4. Verification Commands

* Run full unit test suite (115 tests):
  ```bash
  python -m unittest discover -s tests
  ```
* Run worker integration tests:
  ```bash
  npm test
  ```
* Verify TypeScript compilation:
  ```bash
  npx tsc --noEmit
  ```
* Build final vertical video render:
  ```bash
  npm run build
  ```
