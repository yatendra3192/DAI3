# VideoFlow - Project Context

## Project Location
`C:\Users\user.DESKTOP-H6QDS6N\Desktop\DAI3`

## How to Run
```bash
cd C:\Users\user.DESKTOP-H6QDS6N\Desktop\DAI3
.\venv\Scripts\activate
python app.py
```
Then open: http://localhost:5000

## API Key
FAL_KEY stored in `.env` file

---

## What This Project Is
An n8n-style visual workflow builder for AI video/image creation using fal.ai APIs.

Users can:
- Drag and drop nodes onto a canvas
- Connect nodes to create workflows
- Configure node parameters in properties panel
- Run individual nodes or entire workflow
- View results inline in nodes
- Access all generated/uploaded media in Library

---

## Project Structure
```
DAI3/
├── app.py                    # Flask backend + fal.ai API integration + library storage
├── .env                      # FAL_KEY=5998a7f5-ddea-413c-9915-86f8b37c5d8f:...
├── media_library.json        # Persistent library metadata (auto-created)
├── media/                    # Local copies of generated/uploaded files (auto-created)
├── nodes/
│   └── node_definitions.py   # All node type definitions
├── templates/
│   └── index.html            # Main HTML template
├── static/
│   ├── app.js                # WorkflowBuilder JavaScript class
│   └── styles.css            # All CSS styling
├── venv/                     # Python virtual environment
├── run.bat                   # Windows quick start
└── run.sh                    # Linux/Mac quick start
```

---

## Available Node Types

### Image Generation
- **text_to_image** - GPT Image 1.5 (fal-ai/gpt-image-1-5)
- **text_to_image_fast** - Z-Image Turbo (fal-ai/z-image/turbo)

### Image Editing
- **image_edit** - GPT Image 1.5 Edit (fal-ai/gpt-image-1-5/image-edit)
- **image_to_image** - Z-Image Turbo i2i (fal-ai/z-image/turbo/image-to-image)

### Video Generation
- **text_to_video** - LTX Video (fal-ai/ltx-video-13b-distilled/text-to-video)
- **image_to_video** - LTX Video (fal-ai/ltx-video-13b-distilled/image-to-video)
- **video_extend** - LTX Video Extend (fal-ai/ltx-video-13b-distilled/video-extend)
- **video_multiconditioning** - LTX Multi-conditioning (fal-ai/ltx-video-13b-distilled/multiconditioning)

### Utility
- **prompt_enhancer** - AI-powered prompt enhancement using OpenAI GPT-4.1 mini
- **image_input** - Upload/provide image URL
- **video_input** - Upload/provide video URL
- **output** - Final output node

---

## Key Features Implemented

### 1. Visual Node Editor
- Drag nodes from sidebar to canvas
- Connect output ports to input ports
- Pan and zoom canvas
- Select nodes to edit properties
- Delete nodes with X button or Delete key

### 2. Individual Node Execution
- Each node has a Run button (▶)
- Results display inline in the node (image/video preview)
- Results stored in node.data.result for connected nodes to use

### 3. File Upload
- Files uploaded via `/api/upload` endpoint
- Uses `fal_client.upload_file()` to get fal.ai storage URL
- URL stored in node params for API calls

### 4. Media Library
- Stores all uploaded and generated files
- Filter by: All, Images, Videos, Uploads, Generated
- Actions: Use (applies to selected node), Copy URL, Delete
- Video hover preview
- Clear All option
- **Persistent storage** - saves to `media_library.json`
- **Local file download** - copies files to `media/` folder for offline access
- Shows "Local" badge when file is downloaded, "Syncing" while downloading

### 5. Prompt Enhancer
- AI-powered prompt enhancement using OpenAI GPT-4.1 mini
- Type a basic prompt, click "Enhance" to get a detailed, optimized prompt
- Multiple styles: Cinematic, Photorealistic, Artistic, Anime, 3D Render, General
- Enhanced prompt appears in readonly textarea for easy copying

---

## API Endpoints

### Backend Routes (app.py)
- `GET /` - Main page
- `GET /api/nodes` - Get node definitions
- `POST /api/enhance-prompt` - Enhance prompt using OpenAI GPT-4.1 mini
- `POST /api/execute` - Execute entire workflow
- `POST /api/test-node` - Execute single node
- `POST /api/workflow` - Save workflow
- `POST /api/upload` - Upload file to fal.ai storage
- `GET /api/library` - Get all library items
- `DELETE /api/library/<id>` - Delete library item
- `POST /api/library/clear` - Clear all library items

---

## Key Code Sections

### app.py
- `media_library = []` - In-memory library storage
- `add_to_library()` - Helper to add items
- `execute_node()` - Routes to correct execution function
- `execute_text_to_image()`, `execute_image_to_video()`, etc.

### static/app.js - WorkflowBuilder class
- `setupEventListeners()` - All event bindings
- `renderNode()` - Creates node HTML with run button and result area
- `runSingleNode()` - Executes individual node
- `updateNodeResultPreview()` - Shows result in node
- `openLibrary()`, `loadLibrary()`, `renderLibrary()` - Library functions
- `useLibraryItem()` - Applies library item to selected node

### static/styles.css
- CSS variables for theming (lines 1-30)
- Node styling (lines 300-500)
- Modal styling (lines 690-775)
- Library styling (lines 850-1054)

---

## Development Notes

### To Resume Work
1. Activate venv: `.\venv\Scripts\activate`
2. Run server: `python app.py`
3. Open http://localhost:5000

### Common Issues
- "No input image provided" - File wasn't uploaded, use file input in properties
- Connection not working - Drag from OUTPUT port to INPUT port (not reverse)
- Library empty - Generate some images/videos first, they auto-save

### Future Enhancements (Ideas)
- Persistent workflow saving to disk
- Load saved workflows
- Batch processing
- Progress indicators for long operations
- Undo/redo
- Node grouping
- Export final videos

---

Last Updated: December 27, 2025
