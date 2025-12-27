"""
Video Creation Workflow Builder - n8n-style visual workflow builder for AI video creation
Uses fal.ai APIs for image and video generation
"""

import os
import json
import uuid
import time
import tempfile
import base64
import requests
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import fal_client
from openai import OpenAI

# Load environment variables
load_dotenv()

# Initialize OpenAI client
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Initialize Flask app
app = Flask(__name__)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload

# Storage for uploaded files (URL mapping)
uploaded_files = {}

# Media Library - persistent storage
LIBRARY_FILE = os.path.join(os.path.dirname(__file__), "media_library.json")
MEDIA_FOLDER = os.path.join(os.path.dirname(__file__), "media")

# Create media folder if it doesn't exist
os.makedirs(MEDIA_FOLDER, exist_ok=True)

def download_media(url, item_id, media_type):
    """Download media file from URL and save locally (runs in background)"""
    try:
        # Determine file extension
        if media_type == "video":
            ext = ".mp4"
        else:
            ext = ".png"
            if ".jpg" in url.lower() or ".jpeg" in url.lower():
                ext = ".jpg"
            elif ".webp" in url.lower():
                ext = ".webp"

        filename = f"{item_id}{ext}"
        filepath = os.path.join(MEDIA_FOLDER, filename)

        # Download the file
        response = requests.get(url, timeout=60)
        response.raise_for_status()

        with open(filepath, "wb") as f:
            f.write(response.content)

        # Update library item with local path
        for item in media_library:
            if item["id"] == item_id:
                item["local_file"] = filename
                save_library()
                break

        print(f"Downloaded: {filename}")
    except Exception as e:
        print(f"Failed to download {url}: {e}")

def load_library():
    """Load media library from disk"""
    if os.path.exists(LIBRARY_FILE):
        try:
            with open(LIBRARY_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    return []

def save_library():
    """Save media library to disk"""
    try:
        with open(LIBRARY_FILE, "w") as f:
            json.dump(media_library, f, indent=2)
    except IOError as e:
        print(f"Error saving library: {e}")

# Load library on startup
media_library = load_library()

def add_to_library(url, media_type, source, name=None, prompt=None):
    """Add a file to the media library and download locally"""
    item_id = str(uuid.uuid4())
    item = {
        "id": item_id,
        "url": url,
        "type": media_type,  # "image" or "video"
        "source": source,    # "upload", "generated", "text_to_image", etc.
        "name": name or f"{source}_{len(media_library)+1}",
        "prompt": prompt,
        "created_at": time.time(),
        "local_file": None  # Will be set after download completes
    }
    media_library.append(item)
    save_library()  # Persist to disk

    # Start background download
    thread = threading.Thread(target=download_media, args=(url, item_id, media_type))
    thread.daemon = True
    thread.start()

    return item

# Import node definitions
from nodes.node_definitions import NODE_DEFINITIONS, get_nodes_by_category, get_all_nodes

# Storage for workflows and execution results
workflows = {}
execution_results = {}

# ==================== API EXECUTION FUNCTIONS ====================

def execute_text_to_image(params, inputs=None):
    """Execute text-to-image generation"""
    inputs = inputs or {}
    provider = params.get("provider", "gpt-image-1.5")
    # Use prompt from inputs (connected node) if available, otherwise use params
    prompt = inputs.get("prompt") or params.get("prompt")

    if provider == "gpt-image-1.5":
        endpoint = "fal-ai/gpt-image-1.5"
        arguments = {
            "prompt": prompt,
            "image_size": params.get("image_size", "1024x1024"),
            "quality": params.get("quality", "high"),
            "num_images": params.get("num_images", 1),
            "output_format": "png"
        }
    else:  # z-image-turbo
        endpoint = "fal-ai/z-image/turbo"
        # Convert image size format for z-image
        size_map = {
            "1024x1024": "square",
            "1536x1024": "landscape_4_3",
            "1024x1536": "portrait_4_3"
        }
        arguments = {
            "prompt": prompt,
            "image_size": size_map.get(params.get("image_size", "1024x1024"), "square"),
            "num_inference_steps": params.get("num_inference_steps", 8),
            "num_images": params.get("num_images", 1),
            "output_format": "png"
        }

    result = fal_client.subscribe(endpoint, arguments=arguments)

    # Return the first image URL
    if result and "images" in result and len(result["images"]) > 0:
        image_url = result["images"][0]["url"]
        # Add to library
        add_to_library(image_url, "image", "text_to_image", prompt=prompt)
        return {"image_url": image_url, "all_images": result["images"]}
    return None


def execute_image_edit(params, inputs=None):
    """Execute image editing with GPT Image 1.5"""
    inputs = inputs or {}
    image_url = inputs.get("image_url") or params.get("source_image_url")
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    if not image_url:
        raise ValueError("No input image provided")

    arguments = {
        "prompt": prompt,
        "image_urls": [image_url],
        "image_size": params.get("image_size", "auto"),
        "quality": params.get("quality", "high"),
        "input_fidelity": params.get("input_fidelity", "high"),
        "num_images": 1,
        "output_format": "png"
    }

    result = fal_client.subscribe("fal-ai/gpt-image-1.5/edit", arguments=arguments)

    if result and "images" in result and len(result["images"]) > 0:
        image_url = result["images"][0]["url"]
        add_to_library(image_url, "image", "image_edit", prompt=prompt)
        return {"image_url": image_url}
    return None


def execute_image_to_image(params, inputs=None):
    """Execute image-to-image with Z-Image Turbo"""
    inputs = inputs or {}
    image_url = inputs.get("image_url") or params.get("source_image_url")
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    if not image_url:
        raise ValueError("No input image provided")

    arguments = {
        "prompt": prompt,
        "image_url": image_url,
        "strength": params.get("strength", 0.6),
        "num_inference_steps": params.get("num_inference_steps", 8),
        "image_size": "auto",
        "num_images": 1,
        "output_format": "png"
    }

    result = fal_client.subscribe("fal-ai/z-image/turbo/image-to-image", arguments=arguments)

    if result and "images" in result and len(result["images"]) > 0:
        image_url = result["images"][0]["url"]
        add_to_library(image_url, "image", "image_to_image", prompt=prompt)
        return {"image_url": image_url}
    return None


def execute_text_to_video(params, inputs=None):
    """Execute text-to-video generation"""
    inputs = inputs or {}
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    arguments = {
        "prompt": prompt,
        "negative_prompt": params.get("negative_prompt", "worst quality, inconsistent motion, blurry, jittery, distorted"),
        "resolution": params.get("resolution", "720p"),
        "aspect_ratio": params.get("aspect_ratio", "16:9"),
        "num_frames": params.get("num_frames", 121),
        "frame_rate": params.get("frame_rate", 30),
        "expand_prompt": params.get("expand_prompt", False),
        "enable_safety_checker": True
    }

    result = fal_client.subscribe("fal-ai/ltx-video-13b-distilled", arguments=arguments)

    if result and "video" in result:
        video_url = result["video"]["url"]
        add_to_library(video_url, "video", "text_to_video", prompt=prompt)
        return {"video_url": video_url, "prompt": result.get("prompt")}
    return None


def execute_image_to_video(params, inputs=None):
    """Execute image-to-video generation"""
    inputs = inputs or {}
    image_url = inputs.get("image_url") or params.get("source_image_url")
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    if not image_url:
        raise ValueError("No input image provided")

    arguments = {
        "prompt": prompt,
        "image_url": image_url,
        "negative_prompt": params.get("negative_prompt", "worst quality, inconsistent motion, blurry, jittery, distorted"),
        "resolution": params.get("resolution", "720p"),
        "aspect_ratio": params.get("aspect_ratio", "auto"),
        "num_frames": params.get("num_frames", 121),
        "frame_rate": params.get("frame_rate", 30),
        "enable_safety_checker": True
    }

    result = fal_client.subscribe("fal-ai/ltx-video-13b-distilled/image-to-video", arguments=arguments)

    if result and "video" in result:
        video_url = result["video"]["url"]
        add_to_library(video_url, "video", "image_to_video", prompt=prompt)
        return {"video_url": video_url}
    return None


def execute_video_extend(params, inputs=None):
    """Execute video extension"""
    inputs = inputs or {}
    video_url = inputs.get("video_url") or params.get("source_video_url")
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    if not video_url:
        raise ValueError("No input video provided")

    arguments = {
        "prompt": prompt,
        "negative_prompt": params.get("negative_prompt", "worst quality, inconsistent motion, blurry, jittery, distorted"),
        "resolution": params.get("resolution", "720p"),
        "num_frames": params.get("num_frames", 121),
        "video": {
            "video_url": video_url,
            "reverse_video": params.get("reverse_video", False),
            "start_frame_num": params.get("start_frame_num", 24),
            "strength": 1,
            "conditioning_type": "rgb"
        },
        "enable_safety_checker": True
    }

    result = fal_client.subscribe("fal-ai/ltx-video-13b-distilled/extend", arguments=arguments)

    if result and "video" in result:
        video_url = result["video"]["url"]
        add_to_library(video_url, "video", "video_extend", prompt=prompt)
        return {"video_url": video_url}
    return None


def execute_video_multiconditioning(params, inputs=None):
    """Execute multi-conditioning video generation"""
    inputs = inputs or {}
    images = []
    # Use prompt from inputs if available
    prompt = inputs.get("prompt") or params.get("prompt")

    # Add start image if provided
    start_image = inputs.get("start_image") or params.get("start_image_url")
    if start_image:
        images.append({
            "image_url": start_image,
            "strength": params.get("start_strength", 1.0),
            "start_frame_num": 0
        })

    # Add end image if provided
    end_image = inputs.get("end_image") or params.get("end_image_url")
    if end_image:
        num_frames = params.get("num_frames", 121)
        images.append({
            "image_url": end_image,
            "strength": params.get("end_strength", 1.0),
            "start_frame_num": num_frames - 1
        })

    arguments = {
        "prompt": prompt,
        "negative_prompt": params.get("negative_prompt", "worst quality, inconsistent motion, blurry, jittery, distorted"),
        "resolution": params.get("resolution", "720p"),
        "aspect_ratio": params.get("aspect_ratio", "auto"),
        "num_frames": params.get("num_frames", 121),
        "frame_rate": params.get("frame_rate", 30),
        "images": images,
        "videos": [],
        "enable_safety_checker": True
    }

    result = fal_client.subscribe("fal-ai/ltx-video-13b-distilled/multiconditioning", arguments=arguments)

    if result and "video" in result:
        video_url = result["video"]["url"]
        add_to_library(video_url, "video", "multiconditioning", prompt=prompt)
        return {"video_url": video_url}
    return None


def execute_image_input(params, inputs=None):
    """Handle image input node"""
    return {"image_url": params.get("image_url")}


def execute_video_input(params, inputs=None):
    """Handle video input node"""
    return {"video_url": params.get("video_url")}


def execute_prompt_enhancer(params, inputs=None):
    """Handle prompt enhancer node - returns the enhanced prompt"""
    enhanced_prompt = params.get("enhanced_prompt", "")
    return {"enhanced_prompt": enhanced_prompt}


def execute_output(params, inputs=None):
    """Handle output node"""
    inputs = inputs or {}
    return {
        "media_url": inputs.get("media_url") or inputs.get("image_url") or inputs.get("video_url"),
        "name": params.get("name", "output")
    }


# Map node types to execution functions
NODE_EXECUTORS = {
    "text_to_image": execute_text_to_image,
    "image_edit": execute_image_edit,
    "image_to_image": execute_image_to_image,
    "text_to_video": execute_text_to_video,
    "image_to_video": execute_image_to_video,
    "video_extend": execute_video_extend,
    "video_multiconditioning": execute_video_multiconditioning,
    "image_input": execute_image_input,
    "video_input": execute_video_input,
    "prompt_enhancer": execute_prompt_enhancer,
    "output": execute_output
}


# ==================== WORKFLOW EXECUTION ENGINE ====================

def topological_sort(nodes, connections):
    """Sort nodes in execution order based on connections"""
    # Build adjacency list and in-degree count
    graph = {node["id"]: [] for node in nodes}
    in_degree = {node["id"]: 0 for node in nodes}

    for conn in connections:
        source = conn["source"]
        target = conn["target"]
        if source in graph and target in in_degree:
            graph[source].append(target)
            in_degree[target] += 1

    # Find nodes with no incoming edges
    queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
    sorted_nodes = []

    while queue:
        node_id = queue.pop(0)
        sorted_nodes.append(node_id)

        for neighbor in graph[node_id]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    return sorted_nodes


def execute_workflow(workflow_data):
    """Execute a complete workflow"""
    nodes = workflow_data.get("nodes", [])
    connections = workflow_data.get("connections", [])

    # Create lookup dictionaries
    node_map = {node["id"]: node for node in nodes}

    # Build connection map (target -> [(source, source_output, target_input)])
    connection_map = {}
    for conn in connections:
        target = conn["target"]
        if target not in connection_map:
            connection_map[target] = []
        connection_map[target].append({
            "source": conn["source"],
            "source_output": conn.get("sourceHandle", "output"),
            "target_input": conn.get("targetHandle", "input")
        })

    # Sort nodes
    sorted_node_ids = topological_sort(nodes, connections)

    # Execute nodes in order
    results = {}
    execution_log = []

    for node_id in sorted_node_ids:
        node = node_map.get(node_id)
        if not node:
            continue

        node_type = node.get("type")
        params = node.get("data", {}).get("params", {})

        # Gather inputs from connected nodes
        inputs = {}
        if node_id in connection_map:
            for conn in connection_map[node_id]:
                source_id = conn["source"]
                source_output = conn["source_output"]
                target_input = conn["target_input"]

                if source_id in results:
                    source_result = results[source_id]
                    # Map output to input
                    if source_output in source_result:
                        inputs[target_input] = source_result[source_output]
                    elif "image_url" in source_result:
                        inputs["image_url"] = source_result["image_url"]
                    elif "video_url" in source_result:
                        inputs["video_url"] = source_result["video_url"]
                    # Handle enhanced_prompt -> prompt mapping
                    if "enhanced_prompt" in source_result:
                        inputs["prompt"] = source_result["enhanced_prompt"]
                    # Also pass any URL as media_url
                    if "image_url" in source_result:
                        inputs["media_url"] = source_result["image_url"]
                    elif "video_url" in source_result:
                        inputs["media_url"] = source_result["video_url"]

        # Execute the node
        execution_log.append({
            "node_id": node_id,
            "node_type": node_type,
            "status": "running",
            "timestamp": time.time()
        })

        try:
            executor = NODE_EXECUTORS.get(node_type)
            if executor:
                result = executor(params, inputs)
                results[node_id] = result or {}
                execution_log[-1]["status"] = "completed"
                execution_log[-1]["result"] = result
            else:
                execution_log[-1]["status"] = "skipped"
                execution_log[-1]["error"] = f"Unknown node type: {node_type}"
        except Exception as e:
            execution_log[-1]["status"] = "error"
            execution_log[-1]["error"] = str(e)
            results[node_id] = {"error": str(e)}

    return {
        "results": results,
        "log": execution_log
    }


# ==================== FLASK ROUTES ====================

@app.route("/")
def index():
    """Serve the main application"""
    return render_template("index.html")


@app.route("/api/nodes")
def get_nodes():
    """Get all available node definitions"""
    return jsonify({
        "nodes": get_all_nodes(),
        "categories": get_nodes_by_category()
    })


@app.route("/api/workflow", methods=["POST"])
def save_workflow():
    """Save a workflow"""
    data = request.json
    workflow_id = data.get("id") or str(uuid.uuid4())
    workflows[workflow_id] = {
        "id": workflow_id,
        "name": data.get("name", "Untitled Workflow"),
        "nodes": data.get("nodes", []),
        "connections": data.get("connections", []),
        "created_at": time.time()
    }
    return jsonify({"success": True, "id": workflow_id})


@app.route("/api/workflow/<workflow_id>")
def get_workflow(workflow_id):
    """Get a saved workflow"""
    if workflow_id in workflows:
        return jsonify(workflows[workflow_id])
    return jsonify({"error": "Workflow not found"}), 404


@app.route("/api/workflows")
def list_workflows():
    """List all saved workflows"""
    return jsonify(list(workflows.values()))


@app.route("/api/upload", methods=["POST"])
def upload_file():
    """Upload a file to fal.ai storage and return the URL"""
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400

        # Determine media type
        media_type = "image" if file.content_type.startswith("image") else "video"

        # Save to temp file
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"upload_{uuid.uuid4()}_{file.filename}")
        file.save(temp_path)

        try:
            # Upload to fal.ai storage
            url = fal_client.upload_file(temp_path)

            # Store mapping
            file_id = str(uuid.uuid4())
            uploaded_files[file_id] = url

            # Add to library
            library_item = add_to_library(url, media_type, "upload", name=file.filename)

            return jsonify({
                "success": True,
                "url": url,
                "file_id": file_id,
                "filename": file.filename,
                "library_item": library_item
            })
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/library")
def get_library():
    """Get all items in the media library"""
    return jsonify({
        "success": True,
        "items": sorted(media_library, key=lambda x: x["created_at"], reverse=True)
    })


@app.route("/api/library/<item_id>", methods=["DELETE"])
def delete_library_item(item_id):
    """Delete an item from the library and its local file"""
    global media_library
    # Find and delete local file
    for item in media_library:
        if item["id"] == item_id and item.get("local_file"):
            filepath = os.path.join(MEDIA_FOLDER, item["local_file"])
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except OSError:
                    pass
            break
    media_library = [item for item in media_library if item["id"] != item_id]
    save_library()  # Persist to disk
    return jsonify({"success": True})


@app.route("/api/library/clear", methods=["POST"])
def clear_library():
    """Clear all items from the library and delete local files"""
    global media_library
    # Delete local files
    for item in media_library:
        if item.get("local_file"):
            filepath = os.path.join(MEDIA_FOLDER, item["local_file"])
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except OSError:
                    pass
    media_library = []
    save_library()  # Persist to disk
    return jsonify({"success": True})


@app.route("/media/<filename>")
def serve_media(filename):
    """Serve local media files"""
    return send_from_directory(MEDIA_FOLDER, filename)


@app.route("/api/enhance-prompt", methods=["POST"])
def enhance_prompt():
    """Enhance a prompt using OpenAI GPT-4.1 mini"""
    data = request.json
    original_prompt = data.get("prompt", "")
    style = data.get("style", "cinematic")

    if not original_prompt:
        return jsonify({"success": False, "error": "No prompt provided"})

    # Style-specific instructions
    style_instructions = {
        "cinematic": "Make it cinematic with dramatic lighting, camera angles, and film-like quality descriptions.",
        "photorealistic": "Make it highly photorealistic with detailed descriptions of textures, lighting, and real-world accuracy.",
        "artistic": "Make it artistic with creative, painterly qualities and artistic style references.",
        "anime": "Make it anime-style with appropriate visual characteristics, expressive features, and anime aesthetics.",
        "3d_render": "Make it suitable for 3D rendering with descriptions of materials, lighting, and spatial depth.",
        "general": "Enhance it generally with vivid details, better composition, and clearer subject descriptions."
    }

    style_instruction = style_instructions.get(style, style_instructions["general"])

    system_prompt = f"""You are an expert prompt engineer for AI image and video generation.
Your task is to enhance user prompts to get better generation results.

Rules:
1. Keep the core idea/subject of the original prompt
2. Add vivid, descriptive details about lighting, composition, colors, mood, and atmosphere
3. Include relevant technical terms (camera angles, lens types, lighting setups)
4. Make the prompt specific and detailed but not overly long (aim for 2-4 sentences)
5. {style_instruction}
6. Do NOT add any explanations - just return the enhanced prompt directly
7. Do NOT use quotation marks around the prompt"""

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Enhance this prompt: {original_prompt}"}
            ],
            max_tokens=500,
            temperature=0.7
        )

        enhanced = response.choices[0].message.content.strip()
        return jsonify({"success": True, "enhanced_prompt": enhanced})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/execute", methods=["POST"])
def execute():
    """Execute a workflow"""
    data = request.json

    try:
        result = execute_workflow(data)
        execution_id = str(uuid.uuid4())
        execution_results[execution_id] = result
        return jsonify({
            "success": True,
            "execution_id": execution_id,
            "results": result
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/execute/<execution_id>")
def get_execution(execution_id):
    """Get execution results"""
    if execution_id in execution_results:
        return jsonify(execution_results[execution_id])
    return jsonify({"error": "Execution not found"}), 404


@app.route("/api/test-node", methods=["POST"])
def test_node():
    """Test a single node execution"""
    data = request.json
    node_type = data.get("type")
    params = data.get("params", {})
    inputs = data.get("inputs", {})

    try:
        executor = NODE_EXECUTORS.get(node_type)
        if executor:
            result = executor(params, inputs)
            return jsonify({"success": True, "result": result})
        else:
            return jsonify({"success": False, "error": f"Unknown node type: {node_type}"}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/static/<path:path>")
def serve_static(path):
    """Serve static files"""
    return send_from_directory("static", path)


if __name__ == "__main__":
    print("Starting Video Creation Workflow Builder...")
    print("Open http://localhost:5000 in your browser")
    app.run(debug=True, host="0.0.0.0", port=5000)
