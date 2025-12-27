"""
Node definitions for the Video Creation Workflow Builder.
Each node represents a fal.ai API endpoint.
"""

NODE_DEFINITIONS = {
    # ==================== IMAGE GENERATION NODES ====================
    # GPT Image and Z-Image are combined since they perform similar text-to-image tasks

    "text_to_image": {
        "id": "text_to_image",
        "name": "Text to Image",
        "description": "Generate images from text prompts using GPT Image 1.5 or Z-Image Turbo",
        "category": "Image Generation",
        "color": "#10B981",
        "icon": "image",
        "providers": ["gpt-image-1.5", "z-image-turbo"],
        "inputs": [
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "image_url", "name": "Image URL", "type": "image"}
        ],
        "parameters": [
            {
                "id": "provider",
                "name": "Provider",
                "type": "select",
                "options": [
                    {"value": "gpt-image-1.5", "label": "GPT Image 1.5 (High Quality)"},
                    {"value": "z-image-turbo", "label": "Z-Image Turbo (Fast)"}
                ],
                "default": "gpt-image-1.5"
            },
            {
                "id": "prompt",
                "name": "Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe the image you want to generate..."
            },
            {
                "id": "image_size",
                "name": "Image Size",
                "type": "select",
                "options": [
                    {"value": "1024x1024", "label": "1024x1024 (Square)"},
                    {"value": "1536x1024", "label": "1536x1024 (Landscape)"},
                    {"value": "1024x1536", "label": "1024x1536 (Portrait)"}
                ],
                "default": "1024x1024"
            },
            {
                "id": "quality",
                "name": "Quality",
                "type": "select",
                "options": [
                    {"value": "low", "label": "Low"},
                    {"value": "medium", "label": "Medium"},
                    {"value": "high", "label": "High"}
                ],
                "default": "high",
                "provider_specific": ["gpt-image-1.5"]
            },
            {
                "id": "num_images",
                "name": "Number of Images",
                "type": "number",
                "min": 1,
                "max": 4,
                "default": 1
            },
            {
                "id": "num_inference_steps",
                "name": "Inference Steps",
                "type": "number",
                "min": 1,
                "max": 50,
                "default": 8,
                "provider_specific": ["z-image-turbo"]
            }
        ]
    },

    # ==================== IMAGE EDITING NODES ====================

    "image_edit": {
        "id": "image_edit",
        "name": "Image Edit",
        "description": "Edit images using GPT Image 1.5 - modify existing images with text prompts",
        "category": "Image Editing",
        "color": "#F59E0B",
        "icon": "edit",
        "inputs": [
            {"id": "image_url", "name": "Input Image", "type": "image", "required": True},
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "image_url", "name": "Edited Image", "type": "image"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Edit Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe how to edit the image..."
            },
            {
                "id": "image_size",
                "name": "Image Size",
                "type": "select",
                "options": [
                    {"value": "auto", "label": "Auto"},
                    {"value": "1024x1024", "label": "1024x1024"},
                    {"value": "1536x1024", "label": "1536x1024"},
                    {"value": "1024x1536", "label": "1024x1536"}
                ],
                "default": "auto"
            },
            {
                "id": "quality",
                "name": "Quality",
                "type": "select",
                "options": [
                    {"value": "low", "label": "Low"},
                    {"value": "medium", "label": "Medium"},
                    {"value": "high", "label": "High"}
                ],
                "default": "high"
            },
            {
                "id": "input_fidelity",
                "name": "Input Fidelity",
                "type": "select",
                "options": [
                    {"value": "low", "label": "Low"},
                    {"value": "high", "label": "High"}
                ],
                "default": "high"
            }
        ]
    },

    "image_to_image": {
        "id": "image_to_image",
        "name": "Image to Image",
        "description": "Transform images with Z-Image Turbo - apply style changes while preserving structure",
        "category": "Image Editing",
        "color": "#F59E0B",
        "icon": "transform",
        "inputs": [
            {"id": "image_url", "name": "Input Image", "type": "image", "required": True},
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "image_url", "name": "Output Image", "type": "image"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe the desired output..."
            },
            {
                "id": "strength",
                "name": "Strength",
                "type": "range",
                "min": 0.1,
                "max": 1.0,
                "step": 0.1,
                "default": 0.6
            },
            {
                "id": "num_inference_steps",
                "name": "Inference Steps",
                "type": "number",
                "min": 1,
                "max": 50,
                "default": 8
            }
        ]
    },

    # ==================== VIDEO GENERATION NODES ====================

    "text_to_video": {
        "id": "text_to_video",
        "name": "Text to Video",
        "description": "Generate videos from text prompts using LTX Video",
        "category": "Video Generation",
        "color": "#8B5CF6",
        "icon": "video",
        "inputs": [
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "video_url", "name": "Video URL", "type": "video"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe the video you want to generate..."
            },
            {
                "id": "negative_prompt",
                "name": "Negative Prompt",
                "type": "textarea",
                "default": "worst quality, inconsistent motion, blurry, jittery, distorted",
                "placeholder": "What to avoid in the video..."
            },
            {
                "id": "resolution",
                "name": "Resolution",
                "type": "select",
                "options": [
                    {"value": "480p", "label": "480p"},
                    {"value": "720p", "label": "720p"}
                ],
                "default": "720p"
            },
            {
                "id": "aspect_ratio",
                "name": "Aspect Ratio",
                "type": "select",
                "options": [
                    {"value": "16:9", "label": "16:9 (Landscape)"},
                    {"value": "1:1", "label": "1:1 (Square)"},
                    {"value": "9:16", "label": "9:16 (Portrait)"}
                ],
                "default": "16:9"
            },
            {
                "id": "num_frames",
                "name": "Number of Frames",
                "type": "number",
                "min": 25,
                "max": 257,
                "default": 121
            },
            {
                "id": "frame_rate",
                "name": "Frame Rate",
                "type": "number",
                "min": 15,
                "max": 60,
                "default": 30
            },
            {
                "id": "expand_prompt",
                "name": "Expand Prompt",
                "type": "boolean",
                "default": False
            }
        ]
    },

    "image_to_video": {
        "id": "image_to_video",
        "name": "Image to Video",
        "description": "Animate an image into a video using LTX Video",
        "category": "Video Generation",
        "color": "#8B5CF6",
        "icon": "film",
        "inputs": [
            {"id": "image_url", "name": "Input Image", "type": "image", "required": True},
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "video_url", "name": "Video URL", "type": "video"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Motion Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe the motion/animation..."
            },
            {
                "id": "negative_prompt",
                "name": "Negative Prompt",
                "type": "textarea",
                "default": "worst quality, inconsistent motion, blurry, jittery, distorted"
            },
            {
                "id": "resolution",
                "name": "Resolution",
                "type": "select",
                "options": [
                    {"value": "480p", "label": "480p"},
                    {"value": "720p", "label": "720p"}
                ],
                "default": "720p"
            },
            {
                "id": "aspect_ratio",
                "name": "Aspect Ratio",
                "type": "select",
                "options": [
                    {"value": "auto", "label": "Auto"},
                    {"value": "16:9", "label": "16:9"},
                    {"value": "1:1", "label": "1:1"},
                    {"value": "9:16", "label": "9:16"}
                ],
                "default": "auto"
            },
            {
                "id": "num_frames",
                "name": "Number of Frames",
                "type": "number",
                "min": 25,
                "max": 257,
                "default": 121
            },
            {
                "id": "frame_rate",
                "name": "Frame Rate",
                "type": "number",
                "min": 15,
                "max": 60,
                "default": 30
            }
        ]
    },

    "video_extend": {
        "id": "video_extend",
        "name": "Video Extend",
        "description": "Extend a video with additional generated content using LTX Video",
        "category": "Video Editing",
        "color": "#EC4899",
        "icon": "expand",
        "inputs": [
            {"id": "video_url", "name": "Input Video", "type": "video", "required": True},
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "video_url", "name": "Extended Video", "type": "video"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Extension Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe how to extend the video..."
            },
            {
                "id": "negative_prompt",
                "name": "Negative Prompt",
                "type": "textarea",
                "default": "worst quality, inconsistent motion, blurry, jittery, distorted"
            },
            {
                "id": "resolution",
                "name": "Resolution",
                "type": "select",
                "options": [
                    {"value": "480p", "label": "480p"},
                    {"value": "720p", "label": "720p"}
                ],
                "default": "720p"
            },
            {
                "id": "num_frames",
                "name": "Number of Frames to Add",
                "type": "number",
                "min": 25,
                "max": 257,
                "default": 121
            },
            {
                "id": "start_frame_num",
                "name": "Start Frame",
                "type": "number",
                "min": 0,
                "default": 24
            },
            {
                "id": "reverse_video",
                "name": "Reverse Video",
                "type": "boolean",
                "default": False
            }
        ]
    },

    "video_multiconditioning": {
        "id": "video_multiconditioning",
        "name": "Multi-Conditioning Video",
        "description": "Generate video with multiple image/video conditions for complex transitions",
        "category": "Video Generation",
        "color": "#8B5CF6",
        "icon": "layers",
        "inputs": [
            {"id": "start_image", "name": "Start Image", "type": "image", "required": False},
            {"id": "end_image", "name": "End Image", "type": "image", "required": False},
            {"id": "prompt", "name": "Prompt", "type": "text", "required": False}
        ],
        "outputs": [
            {"id": "video_url", "name": "Video URL", "type": "video"}
        ],
        "parameters": [
            {
                "id": "prompt",
                "name": "Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Describe the video transition..."
            },
            {
                "id": "negative_prompt",
                "name": "Negative Prompt",
                "type": "textarea",
                "default": "worst quality, inconsistent motion, blurry, jittery, distorted"
            },
            {
                "id": "resolution",
                "name": "Resolution",
                "type": "select",
                "options": [
                    {"value": "480p", "label": "480p"},
                    {"value": "720p", "label": "720p"}
                ],
                "default": "720p"
            },
            {
                "id": "aspect_ratio",
                "name": "Aspect Ratio",
                "type": "select",
                "options": [
                    {"value": "auto", "label": "Auto"},
                    {"value": "16:9", "label": "16:9"},
                    {"value": "1:1", "label": "1:1"},
                    {"value": "9:16", "label": "9:16"}
                ],
                "default": "auto"
            },
            {
                "id": "num_frames",
                "name": "Number of Frames",
                "type": "number",
                "min": 25,
                "max": 257,
                "default": 121
            },
            {
                "id": "start_strength",
                "name": "Start Image Strength",
                "type": "range",
                "min": 0.1,
                "max": 1.0,
                "step": 0.1,
                "default": 1.0
            },
            {
                "id": "end_strength",
                "name": "End Image Strength",
                "type": "range",
                "min": 0.1,
                "max": 1.0,
                "step": 0.1,
                "default": 1.0
            }
        ]
    },

    # ==================== UTILITY NODES ====================

    "prompt_enhancer": {
        "id": "prompt_enhancer",
        "name": "Prompt Enhancer",
        "description": "Enhance your prompts using AI to get better image/video generation results",
        "category": "Utility",
        "color": "#06B6D4",
        "icon": "sparkle",
        "inputs": [],
        "outputs": [
            {"id": "enhanced_prompt", "name": "Enhanced Prompt", "type": "text"}
        ],
        "parameters": [
            {
                "id": "original_prompt",
                "name": "Your Prompt",
                "type": "textarea",
                "required": True,
                "placeholder": "Enter your basic prompt idea..."
            },
            {
                "id": "enhance_button",
                "name": "Enhance",
                "type": "button",
                "action": "enhance_prompt"
            },
            {
                "id": "enhanced_prompt",
                "name": "Enhanced Prompt",
                "type": "textarea",
                "readonly": True,
                "placeholder": "Enhanced prompt will appear here..."
            },
            {
                "id": "style",
                "name": "Enhancement Style",
                "type": "select",
                "options": [
                    {"value": "cinematic", "label": "Cinematic"},
                    {"value": "photorealistic", "label": "Photorealistic"},
                    {"value": "artistic", "label": "Artistic"},
                    {"value": "anime", "label": "Anime"},
                    {"value": "3d_render", "label": "3D Render"},
                    {"value": "general", "label": "General"}
                ],
                "default": "cinematic"
            }
        ]
    },

    "image_input": {
        "id": "image_input",
        "name": "Image Input",
        "description": "Upload or provide a URL for an input image",
        "category": "Input",
        "color": "#6366F1",
        "icon": "upload",
        "inputs": [],
        "outputs": [
            {"id": "image_url", "name": "Image URL", "type": "image"}
        ],
        "parameters": [
            {
                "id": "image_url",
                "name": "Image URL",
                "type": "text",
                "placeholder": "Enter image URL or upload..."
            },
            {
                "id": "upload",
                "name": "Upload Image",
                "type": "file",
                "accept": "image/*"
            }
        ]
    },

    "video_input": {
        "id": "video_input",
        "name": "Video Input",
        "description": "Upload or provide a URL for an input video",
        "category": "Input",
        "color": "#6366F1",
        "icon": "upload",
        "inputs": [],
        "outputs": [
            {"id": "video_url", "name": "Video URL", "type": "video"}
        ],
        "parameters": [
            {
                "id": "video_url",
                "name": "Video URL",
                "type": "text",
                "placeholder": "Enter video URL or upload..."
            },
            {
                "id": "upload",
                "name": "Upload Video",
                "type": "file",
                "accept": "video/*"
            }
        ]
    },

    "output": {
        "id": "output",
        "name": "Output",
        "description": "Final output node - displays and saves results",
        "category": "Output",
        "color": "#EF4444",
        "icon": "download",
        "inputs": [
            {"id": "media_url", "name": "Media", "type": "any", "required": True}
        ],
        "outputs": [],
        "parameters": [
            {
                "id": "name",
                "name": "Output Name",
                "type": "text",
                "default": "output"
            }
        ]
    }
}

# Group nodes by category
def get_nodes_by_category():
    categories = {}
    for node_id, node in NODE_DEFINITIONS.items():
        category = node.get("category", "Other")
        if category not in categories:
            categories[category] = []
        categories[category].append(node)
    return categories

# Get all node types
def get_all_nodes():
    return list(NODE_DEFINITIONS.values())
