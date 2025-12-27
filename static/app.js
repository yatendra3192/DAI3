/**
 * Video Creation Workflow Builder - Main Application
 * n8n-style visual workflow builder for AI video creation
 */

class WorkflowBuilder {
    constructor() {
        this.nodes = [];
        this.connections = [];
        this.nodeDefinitions = {};
        this.selectedNode = null;
        this.draggedNode = null;
        this.connectingFrom = null;
        this.zoom = 1;
        this.pan = { x: 0, y: 0 };
        this.nodeIdCounter = 0;

        this.init();
    }

    async init() {
        await this.loadNodeDefinitions();
        this.setupEventListeners();
        this.renderNodePalette();
    }

    async loadNodeDefinitions() {
        try {
            const response = await fetch('/api/nodes');
            const data = await response.json();
            this.nodeDefinitions = {};
            data.nodes.forEach(node => {
                this.nodeDefinitions[node.id] = node;
            });
            this.categories = data.categories;
        } catch (error) {
            console.error('Failed to load node definitions:', error);
        }
    }

    setupEventListeners() {
        // Canvas events
        const canvas = document.getElementById('canvas');
        const nodesLayer = document.getElementById('nodes-layer');

        canvas.addEventListener('mousedown', (e) => this.onCanvasMouseDown(e));
        canvas.addEventListener('mousemove', (e) => this.onCanvasMouseMove(e));
        canvas.addEventListener('mouseup', (e) => this.onCanvasMouseUp(e));
        canvas.addEventListener('wheel', (e) => this.onCanvasWheel(e));
        canvas.addEventListener('dragover', (e) => e.preventDefault());
        canvas.addEventListener('drop', (e) => this.onCanvasDrop(e));

        // Toolbar events
        document.getElementById('zoom-in').addEventListener('click', () => this.setZoom(this.zoom + 0.1));
        document.getElementById('zoom-out').addEventListener('click', () => this.setZoom(this.zoom - 0.1));
        document.getElementById('fit-view').addEventListener('click', () => this.fitView());

        // Header buttons
        document.getElementById('run-btn').addEventListener('click', () => this.executeWorkflow());
        document.getElementById('save-btn').addEventListener('click', () => this.saveWorkflow());
        document.getElementById('clear-btn').addEventListener('click', () => this.clearWorkflow());

        // Properties panel
        document.getElementById('close-properties').addEventListener('click', () => this.closePropertiesPanel());

        // Results modal
        document.getElementById('close-results').addEventListener('click', () => this.closeResultsModal());

        // Search
        document.getElementById('node-search').addEventListener('input', (e) => this.filterNodes(e.target.value));

        // Library
        document.getElementById('library-btn').addEventListener('click', () => this.openLibrary());
        document.getElementById('close-library').addEventListener('click', () => this.closeLibrary());
        document.getElementById('refresh-library').addEventListener('click', () => this.loadLibrary());
        document.getElementById('clear-library').addEventListener('click', () => this.clearLibrary());

        // Library filters
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.filterLibrary(e.target.dataset.filter));
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.onKeyDown(e));
    }

    renderNodePalette() {
        const palette = document.getElementById('node-palette');
        palette.innerHTML = '';

        for (const [categoryName, nodes] of Object.entries(this.categories)) {
            const categoryDiv = document.createElement('div');
            categoryDiv.className = 'category';
            categoryDiv.innerHTML = `<div class="category-title">${categoryName}</div>`;

            nodes.forEach(node => {
                const nodeItem = document.createElement('div');
                nodeItem.className = 'node-item';
                nodeItem.draggable = true;
                nodeItem.dataset.nodeType = node.id;

                const iconClass = this.getCategoryClass(node.category);
                nodeItem.innerHTML = `
                    <div class="node-icon ${iconClass}">${this.getNodeIcon(node.icon)}</div>
                    <div class="node-info">
                        <h4>${node.name}</h4>
                        <p>${node.description}</p>
                    </div>
                `;

                nodeItem.addEventListener('dragstart', (e) => {
                    e.dataTransfer.setData('nodeType', node.id);
                });

                categoryDiv.appendChild(nodeItem);
            });

            palette.appendChild(categoryDiv);
        }
    }

    getCategoryClass(category) {
        const map = {
            'Image Generation': 'image-generation',
            'Image Editing': 'image-editing',
            'Video Generation': 'video-generation',
            'Video Editing': 'video-editing',
            'Input': 'input',
            'Output': 'output',
            'Utility': 'utility'
        };
        return map[category] || 'input';
    }

    getNodeIcon(iconName) {
        const icons = {
            'image': '&#128444;',
            'edit': '&#9998;',
            'transform': '&#8644;',
            'video': '&#127909;',
            'film': '&#127902;',
            'expand': '&#8596;',
            'layers': '&#9783;',
            'upload': '&#8679;',
            'download': '&#8681;',
            'sparkle': '&#10024;'
        };
        return icons[iconName] || '&#9733;';
    }

    onCanvasDrop(e) {
        e.preventDefault();
        const nodeType = e.dataTransfer.getData('nodeType');
        if (!nodeType) return;

        const canvas = document.getElementById('canvas');
        const rect = canvas.getBoundingClientRect();
        const x = (e.clientX - rect.left - this.pan.x) / this.zoom;
        const y = (e.clientY - rect.top - this.pan.y) / this.zoom;

        this.addNode(nodeType, x, y);
    }

    addNode(nodeType, x, y) {
        const definition = this.nodeDefinitions[nodeType];
        if (!definition) return;

        const node = {
            id: `node_${++this.nodeIdCounter}`,
            type: nodeType,
            x: x,
            y: y,
            data: {
                params: this.getDefaultParams(definition)
            }
        };

        this.nodes.push(node);
        this.renderNode(node);
        this.selectNode(node);
    }

    getDefaultParams(definition) {
        const params = {};
        definition.parameters.forEach(param => {
            if (param.default !== undefined) {
                params[param.id] = param.default;
            }
        });
        return params;
    }

    renderNode(node) {
        const definition = this.nodeDefinitions[node.type];
        if (!definition) return;

        const nodeElement = document.createElement('div');
        nodeElement.className = 'workflow-node';
        nodeElement.id = node.id;
        nodeElement.style.left = `${node.x}px`;
        nodeElement.style.top = `${node.y}px`;

        const iconClass = this.getCategoryClass(definition.category);

        nodeElement.innerHTML = `
            <div class="node-header">
                <div class="node-header-icon ${iconClass}">${this.getNodeIcon(definition.icon)}</div>
                <span class="node-header-title">${definition.name}</span>
                <button class="node-run" data-node-id="${node.id}" title="Run this node">&#9654;</button>
                <button class="node-delete" data-node-id="${node.id}">&times;</button>
            </div>
            <div class="node-body">
                <div class="node-result" id="result-${node.id}" style="display: none;">
                    <div class="result-preview"></div>
                    <div class="result-status"></div>
                </div>
                <div class="node-ports">
                    <div class="node-inputs">
                        ${definition.inputs.map(input => `
                            <div class="node-port">
                                <div class="port-handle input ${input.type}"
                                     data-node-id="${node.id}"
                                     data-port-id="${input.id}"
                                     data-port-type="input"
                                     data-media-type="${input.type}"></div>
                                <span>${input.name}</span>
                            </div>
                        `).join('')}
                    </div>
                    <div class="node-outputs">
                        ${definition.outputs.map(output => `
                            <div class="node-port">
                                <span>${output.name}</span>
                                <div class="port-handle output ${output.type}"
                                     data-node-id="${node.id}"
                                     data-port-id="${output.id}"
                                     data-port-type="output"
                                     data-media-type="${output.type}"></div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;

        // Node events
        nodeElement.addEventListener('mousedown', (e) => this.onNodeMouseDown(e, node));
        nodeElement.addEventListener('click', (e) => {
            e.stopPropagation();
            this.selectNode(node);
        });

        // Run button
        nodeElement.querySelector('.node-run').addEventListener('click', (e) => {
            e.stopPropagation();
            this.runSingleNode(node);
        });

        // Delete button
        nodeElement.querySelector('.node-delete').addEventListener('click', (e) => {
            e.stopPropagation();
            this.deleteNode(node.id);
        });

        // Port events
        nodeElement.querySelectorAll('.port-handle').forEach(port => {
            port.addEventListener('mousedown', (e) => this.onPortMouseDown(e, port));
            port.addEventListener('mouseup', (e) => this.onPortMouseUp(e, port));
        });

        document.getElementById('nodes-layer').appendChild(nodeElement);
    }

    onNodeMouseDown(e, node) {
        if (e.target.classList.contains('port-handle') || e.target.classList.contains('node-delete') || e.target.classList.contains('node-run')) {
            return;
        }

        this.draggedNode = {
            node: node,
            offsetX: e.clientX - node.x * this.zoom - this.pan.x,
            offsetY: e.clientY - node.y * this.zoom - this.pan.y
        };
    }

    onCanvasMouseDown(e) {
        if (e.target.id === 'canvas' || e.target.classList.contains('nodes-layer')) {
            this.deselectNode();

            // Start panning
            this.isPanning = true;
            this.panStart = { x: e.clientX - this.pan.x, y: e.clientY - this.pan.y };
        }
    }

    onCanvasMouseMove(e) {
        if (this.draggedNode) {
            const node = this.draggedNode.node;
            node.x = (e.clientX - this.draggedNode.offsetX - this.pan.x) / this.zoom;
            node.y = (e.clientY - this.draggedNode.offsetY - this.pan.y) / this.zoom;

            const nodeElement = document.getElementById(node.id);
            nodeElement.style.left = `${node.x}px`;
            nodeElement.style.top = `${node.y}px`;

            this.updateConnections();
        } else if (this.connectingFrom) {
            this.updateConnectionPreview(e);
        } else if (this.isPanning) {
            this.pan.x = e.clientX - this.panStart.x;
            this.pan.y = e.clientY - this.panStart.y;
            this.updateCanvasTransform();
        }
    }

    onCanvasMouseUp(e) {
        this.draggedNode = null;
        this.isPanning = false;

        if (this.connectingFrom) {
            this.cancelConnection();
        }
    }

    onCanvasWheel(e) {
        e.preventDefault();
        const delta = e.deltaY > 0 ? -0.1 : 0.1;
        this.setZoom(this.zoom + delta);
    }

    setZoom(newZoom) {
        this.zoom = Math.min(Math.max(newZoom, 0.25), 2);
        document.getElementById('zoom-level').textContent = `${Math.round(this.zoom * 100)}%`;
        this.updateCanvasTransform();
    }

    updateCanvasTransform() {
        const nodesLayer = document.getElementById('nodes-layer');
        const svg = document.getElementById('connections-svg');

        nodesLayer.style.transform = `translate(${this.pan.x}px, ${this.pan.y}px) scale(${this.zoom})`;
        svg.style.transform = `translate(${this.pan.x}px, ${this.pan.y}px) scale(${this.zoom})`;
    }

    fitView() {
        if (this.nodes.length === 0) {
            this.pan = { x: 0, y: 0 };
            this.setZoom(1);
            return;
        }

        const bounds = this.getNodesBounds();
        const canvas = document.getElementById('canvas');
        const canvasRect = canvas.getBoundingClientRect();

        const padding = 50;
        const scaleX = (canvasRect.width - padding * 2) / (bounds.maxX - bounds.minX + 200);
        const scaleY = (canvasRect.height - padding * 2) / (bounds.maxY - bounds.minY + 100);

        this.zoom = Math.min(scaleX, scaleY, 1);
        this.pan.x = padding - bounds.minX * this.zoom;
        this.pan.y = padding - bounds.minY * this.zoom;

        document.getElementById('zoom-level').textContent = `${Math.round(this.zoom * 100)}%`;
        this.updateCanvasTransform();
    }

    getNodesBounds() {
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;

        this.nodes.forEach(node => {
            minX = Math.min(minX, node.x);
            minY = Math.min(minY, node.y);
            maxX = Math.max(maxX, node.x);
            maxY = Math.max(maxY, node.y);
        });

        return { minX, minY, maxX, maxY };
    }

    onPortMouseDown(e, port) {
        e.stopPropagation();

        if (port.dataset.portType === 'output') {
            this.connectingFrom = {
                nodeId: port.dataset.nodeId,
                portId: port.dataset.portId,
                mediaType: port.dataset.mediaType,
                element: port
            };

            // Create preview line
            const svg = document.getElementById('connections-svg');
            const preview = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            preview.classList.add('connection', 'connection-preview');
            preview.id = 'connection-preview';
            svg.appendChild(preview);
        }
    }

    onPortMouseUp(e, port) {
        e.stopPropagation();

        if (this.connectingFrom && port.dataset.portType === 'input') {
            const sourceNodeId = this.connectingFrom.nodeId;
            const targetNodeId = port.dataset.nodeId;

            if (sourceNodeId !== targetNodeId) {
                // Remove existing connection to this input
                this.connections = this.connections.filter(
                    c => !(c.target === targetNodeId && c.targetHandle === port.dataset.portId)
                );

                // Add new connection
                this.connections.push({
                    id: `conn_${Date.now()}`,
                    source: sourceNodeId,
                    sourceHandle: this.connectingFrom.portId,
                    target: targetNodeId,
                    targetHandle: port.dataset.portId
                });

                this.updateConnections();

                // Mark ports as connected
                this.connectingFrom.element.classList.add('connected');
                port.classList.add('connected');
            }
        }

        this.cancelConnection();
    }

    cancelConnection() {
        this.connectingFrom = null;
        const preview = document.getElementById('connection-preview');
        if (preview) preview.remove();
    }

    updateConnectionPreview(e) {
        const preview = document.getElementById('connection-preview');
        if (!preview || !this.connectingFrom) return;

        const sourcePort = this.connectingFrom.element;
        const sourceRect = sourcePort.getBoundingClientRect();
        const canvas = document.getElementById('canvas');
        const canvasRect = canvas.getBoundingClientRect();

        const startX = (sourceRect.left + sourceRect.width / 2 - canvasRect.left - this.pan.x) / this.zoom;
        const startY = (sourceRect.top + sourceRect.height / 2 - canvasRect.top - this.pan.y) / this.zoom;
        const endX = (e.clientX - canvasRect.left - this.pan.x) / this.zoom;
        const endY = (e.clientY - canvasRect.top - this.pan.y) / this.zoom;

        const path = this.createConnectionPath(startX, startY, endX, endY);
        preview.setAttribute('d', path);
    }

    updateConnections() {
        const svg = document.getElementById('connections-svg');
        const canvas = document.getElementById('canvas');
        const canvasRect = canvas.getBoundingClientRect();

        // Remove existing connections (except preview)
        svg.querySelectorAll('.connection:not(.connection-preview)').forEach(el => el.remove());

        this.connections.forEach(conn => {
            const sourceNode = document.getElementById(conn.source);
            const targetNode = document.getElementById(conn.target);

            if (!sourceNode || !targetNode) return;

            const sourcePort = sourceNode.querySelector(`.port-handle[data-port-id="${conn.sourceHandle}"]`);
            const targetPort = targetNode.querySelector(`.port-handle[data-port-id="${conn.targetHandle}"]`);

            if (!sourcePort || !targetPort) return;

            const sourceRect = sourcePort.getBoundingClientRect();
            const targetRect = targetPort.getBoundingClientRect();

            const startX = (sourceRect.left + sourceRect.width / 2 - canvasRect.left - this.pan.x) / this.zoom;
            const startY = (sourceRect.top + sourceRect.height / 2 - canvasRect.top - this.pan.y) / this.zoom;
            const endX = (targetRect.left + targetRect.width / 2 - canvasRect.left - this.pan.x) / this.zoom;
            const endY = (targetRect.top + targetRect.height / 2 - canvasRect.top - this.pan.y) / this.zoom;

            const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            path.classList.add('connection');
            path.setAttribute('d', this.createConnectionPath(startX, startY, endX, endY));
            path.dataset.connectionId = conn.id;
            svg.appendChild(path);
        });
    }

    createConnectionPath(x1, y1, x2, y2) {
        const dx = Math.abs(x2 - x1);
        const controlOffset = Math.min(dx * 0.5, 100);

        return `M ${x1} ${y1} C ${x1 + controlOffset} ${y1}, ${x2 - controlOffset} ${y2}, ${x2} ${y2}`;
    }

    selectNode(node) {
        this.deselectNode();
        this.selectedNode = node;

        const nodeElement = document.getElementById(node.id);
        if (nodeElement) {
            nodeElement.classList.add('selected');
        }

        this.openPropertiesPanel(node);
    }

    deselectNode() {
        if (this.selectedNode) {
            const nodeElement = document.getElementById(this.selectedNode.id);
            if (nodeElement) {
                nodeElement.classList.remove('selected');
            }
        }
        this.selectedNode = null;
        this.closePropertiesPanel();
    }

    deleteNode(nodeId) {
        // Remove connections
        this.connections = this.connections.filter(
            c => c.source !== nodeId && c.target !== nodeId
        );

        // Remove node
        this.nodes = this.nodes.filter(n => n.id !== nodeId);

        // Remove element
        const nodeElement = document.getElementById(nodeId);
        if (nodeElement) nodeElement.remove();

        // Update
        this.updateConnections();

        if (this.selectedNode && this.selectedNode.id === nodeId) {
            this.deselectNode();
        }
    }

    openPropertiesPanel(node) {
        const panel = document.getElementById('properties-panel');
        const content = document.getElementById('properties-content');
        const definition = this.nodeDefinitions[node.type];

        if (!definition) return;

        let html = `<h3 style="margin-bottom: 16px; font-size: 16px;">${definition.name}</h3>`;

        definition.parameters.forEach(param => {
            html += this.renderPropertyInput(param, node.data.params[param.id]);
        });

        content.innerHTML = html;
        panel.classList.add('open');

        // Bind input events
        content.querySelectorAll('.property-input, input[type="checkbox"], input[type="range"]').forEach(input => {
            input.addEventListener('change', (e) => this.onPropertyChange(e, node));
            input.addEventListener('input', (e) => {
                if (e.target.type === 'range') {
                    e.target.parentNode.querySelector('span').textContent = e.target.value;
                }
            });
        });

        // Bind file upload events
        content.querySelectorAll('.file-input').forEach(input => {
            input.addEventListener('change', (e) => this.handleFileUpload(e, node));
        });

        // Bind enhance button events
        content.querySelectorAll('.enhance-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.handleEnhancePrompt(e, node));
        });
    }

    async handleFileUpload(e, node) {
        const file = e.target.files[0];
        if (!file) return;

        const paramId = e.target.dataset.paramId;
        const statusEl = document.getElementById(`upload-status-${paramId}`);

        statusEl.innerHTML = '<span style="color: var(--warning);">Uploading to fal.ai...</span>';

        try {
            const formData = new FormData();
            formData.append('file', file);

            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                // Store the URL in the node params
                node.data.params['image_url'] = result.url;
                statusEl.innerHTML = `<span style="color: var(--success);">Uploaded: ${result.filename}</span>`;
                console.log('File uploaded:', result.url);
            } else {
                statusEl.innerHTML = `<span style="color: var(--error);">Error: ${result.error}</span>`;
            }
        } catch (error) {
            statusEl.innerHTML = `<span style="color: var(--error);">Upload failed: ${error.message}</span>`;
        }
    }

    async handleEnhancePrompt(e, node) {
        e.preventDefault();
        const statusEl = document.getElementById('enhance-status');
        const originalPromptEl = document.getElementById('param-original_prompt');
        const enhancedPromptEl = document.getElementById('param-enhanced_prompt');
        const styleEl = document.getElementById('param-style');

        const originalPrompt = originalPromptEl?.value?.trim();
        const style = styleEl?.value || 'cinematic';

        if (!originalPrompt) {
            statusEl.innerHTML = '<span style="color: var(--error);">Please enter a prompt first</span>';
            return;
        }

        // Disable button and show loading
        e.target.disabled = true;
        e.target.innerHTML = '&#8987; Enhancing...';
        statusEl.innerHTML = '<span style="color: var(--warning);">Processing with AI...</span>';

        try {
            const response = await fetch('/api/enhance-prompt', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    prompt: originalPrompt,
                    style: style
                })
            });

            const result = await response.json();

            if (result.success) {
                // Update the enhanced prompt textarea
                if (enhancedPromptEl) {
                    enhancedPromptEl.value = result.enhanced_prompt;
                    node.data.params['enhanced_prompt'] = result.enhanced_prompt;
                }
                statusEl.innerHTML = '<span style="color: var(--success);">Prompt enhanced successfully!</span>';
            } else {
                statusEl.innerHTML = `<span style="color: var(--error);">Error: ${result.error}</span>`;
            }
        } catch (error) {
            statusEl.innerHTML = `<span style="color: var(--error);">Failed: ${error.message}</span>`;
        } finally {
            // Re-enable button
            e.target.disabled = false;
            e.target.innerHTML = '&#10024; Enhance';
        }
    }

    renderPropertyInput(param, value) {
        const currentValue = value !== undefined ? value : param.default;

        let inputHtml = '';

        switch (param.type) {
            case 'text':
                inputHtml = `<input type="text" class="property-input" id="param-${param.id}"
                             value="${currentValue || ''}" placeholder="${param.placeholder || ''}">`;
                break;

            case 'textarea':
                const readonlyAttr = param.readonly ? 'readonly' : '';
                const readonlyClass = param.readonly ? 'readonly' : '';
                inputHtml = `<textarea class="property-input ${readonlyClass}" id="param-${param.id}"
                             placeholder="${param.placeholder || ''}" ${readonlyAttr}>${currentValue || ''}</textarea>`;
                break;

            case 'number':
                inputHtml = `<input type="number" class="property-input" id="param-${param.id}"
                             value="${currentValue}" min="${param.min || 0}" max="${param.max || 9999}">`;
                break;

            case 'select':
                inputHtml = `<select class="property-input" id="param-${param.id}">
                    ${param.options.map(opt =>
                        `<option value="${opt.value}" ${opt.value === currentValue ? 'selected' : ''}>${opt.label}</option>`
                    ).join('')}
                </select>`;
                break;

            case 'range':
                inputHtml = `<div class="property-range">
                    <input type="range" id="param-${param.id}"
                           value="${currentValue}" min="${param.min || 0}" max="${param.max || 1}" step="${param.step || 0.1}">
                    <span>${currentValue}</span>
                </div>`;
                break;

            case 'boolean':
                inputHtml = `<div class="property-checkbox">
                    <input type="checkbox" id="param-${param.id}" ${currentValue ? 'checked' : ''}>
                    <label for="param-${param.id}">Enable</label>
                </div>`;
                break;

            case 'file':
                inputHtml = `
                    <input type="file" class="property-input file-input" id="param-${param.id}" accept="${param.accept || '*'}" data-param-id="${param.id}">
                    <div class="upload-status" id="upload-status-${param.id}" style="margin-top: 8px; font-size: 12px; color: var(--text-secondary);"></div>
                `;
                break;

            case 'button':
                inputHtml = `
                    <button class="btn btn-primary enhance-btn" id="param-${param.id}" data-action="${param.action || ''}">
                        &#10024; ${param.name}
                    </button>
                    <div class="enhance-status" id="enhance-status" style="margin-top: 8px; font-size: 12px;"></div>
                `;
                break;

            default:
                inputHtml = `<input type="text" class="property-input" id="param-${param.id}" value="${currentValue || ''}">`;
        }

        return `
            <div class="property-group">
                <label class="property-label">${param.name}</label>
                ${inputHtml}
            </div>
        `;
    }

    onPropertyChange(e, node) {
        const paramId = e.target.id.replace('param-', '');
        let value = e.target.value;

        if (e.target.type === 'checkbox') {
            value = e.target.checked;
        } else if (e.target.type === 'number' || e.target.type === 'range') {
            value = parseFloat(value);
        }

        node.data.params[paramId] = value;
    }

    closePropertiesPanel() {
        document.getElementById('properties-panel').classList.remove('open');
    }

    filterNodes(searchTerm) {
        const items = document.querySelectorAll('.node-item');
        const term = searchTerm.toLowerCase();

        items.forEach(item => {
            const name = item.querySelector('h4').textContent.toLowerCase();
            const desc = item.querySelector('p').textContent.toLowerCase();

            if (name.includes(term) || desc.includes(term)) {
                item.style.display = 'flex';
            } else {
                item.style.display = 'none';
            }
        });
    }

    onKeyDown(e) {
        if (e.key === 'Delete' || e.key === 'Backspace') {
            if (this.selectedNode && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
                this.deleteNode(this.selectedNode.id);
            }
        }

        if (e.key === 'Escape') {
            this.cancelConnection();
            this.deselectNode();
        }
    }

    async executeWorkflow() {
        if (this.nodes.length === 0) {
            alert('Please add some nodes to the workflow first.');
            return;
        }

        const loading = document.getElementById('loading-overlay');
        const loadingText = document.getElementById('loading-text');
        loading.classList.add('show');

        try {
            const workflowData = {
                nodes: this.nodes,
                connections: this.connections
            };

            loadingText.textContent = 'Executing workflow... This may take a few minutes.';

            const response = await fetch('/api/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(workflowData)
            });

            const result = await response.json();

            loading.classList.remove('show');

            if (result.success) {
                // Update node results inline
                this.updateNodeResults(result.results);
                this.showResults(result.results);
            } else {
                alert('Execution failed: ' + result.error);
            }
        } catch (error) {
            loading.classList.remove('show');
            alert('Execution error: ' + error.message);
        }
    }

    async runSingleNode(node) {
        const resultEl = document.getElementById(`result-${node.id}`);
        const previewEl = resultEl.querySelector('.result-preview');
        const statusEl = resultEl.querySelector('.result-status');

        // Show result section with loading state
        resultEl.style.display = 'block';
        previewEl.innerHTML = '';
        statusEl.innerHTML = '<span style="color: var(--warning);">Running...</span>';

        // Gather inputs from connected nodes
        const inputs = {};
        this.connections
            .filter(c => c.target === node.id)
            .forEach(conn => {
                const sourceNode = this.nodes.find(n => n.id === conn.source);
                if (sourceNode && sourceNode.data.result) {
                    const result = sourceNode.data.result;
                    if (result.image_url) {
                        inputs['image_url'] = result.image_url;
                    }
                    if (result.video_url) {
                        inputs['video_url'] = result.video_url;
                    }
                }
            });

        try {
            const response = await fetch('/api/test-node', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    type: node.type,
                    params: node.data.params,
                    inputs: inputs
                })
            });

            const result = await response.json();

            if (result.success && result.result) {
                // Store result in node
                node.data.result = result.result;

                // Update preview
                this.updateNodeResultPreview(node, result.result);
                statusEl.innerHTML = '<span style="color: var(--success);">Completed</span>';
            } else {
                statusEl.innerHTML = `<span style="color: var(--error);">Error: ${result.error || 'Unknown error'}</span>`;
            }
        } catch (error) {
            statusEl.innerHTML = `<span style="color: var(--error);">Error: ${error.message}</span>`;
        }
    }

    updateNodeResultPreview(node, result) {
        const resultEl = document.getElementById(`result-${node.id}`);
        const previewEl = resultEl.querySelector('.result-preview');

        if (result.image_url) {
            previewEl.innerHTML = `
                <img src="${result.image_url}" class="node-result-image" alt="Result">
                <a href="${result.image_url}" target="_blank" class="result-link">Open</a>
            `;
        } else if (result.video_url) {
            previewEl.innerHTML = `
                <video src="${result.video_url}" class="node-result-video" controls></video>
                <a href="${result.video_url}" target="_blank" class="result-link">Open</a>
            `;
        }
    }

    updateNodeResults(results) {
        // Update all nodes with their results from workflow execution
        results.log.forEach(logEntry => {
            const node = this.nodes.find(n => n.id === logEntry.node_id);
            if (node && logEntry.result) {
                node.data.result = logEntry.result;

                const resultEl = document.getElementById(`result-${node.id}`);
                if (resultEl) {
                    resultEl.style.display = 'block';
                    const statusEl = resultEl.querySelector('.result-status');

                    if (logEntry.status === 'completed') {
                        this.updateNodeResultPreview(node, logEntry.result);
                        statusEl.innerHTML = '<span style="color: var(--success);">Completed</span>';
                    } else if (logEntry.status === 'error') {
                        statusEl.innerHTML = `<span style="color: var(--error);">Error: ${logEntry.error}</span>`;
                    }
                }
            }
        });
    }

    showResults(results) {
        const modal = document.getElementById('results-modal');
        const content = document.getElementById('results-content');

        let html = '';

        results.log.forEach(logEntry => {
            const node = this.nodes.find(n => n.id === logEntry.node_id);
            const definition = node ? this.nodeDefinitions[node.type] : null;
            const nodeName = definition ? definition.name : logEntry.node_type;

            html += `
                <div class="result-item">
                    <h3>
                        ${nodeName}
                        <span class="result-status ${logEntry.status}">${logEntry.status}</span>
                    </h3>
            `;

            if (logEntry.result) {
                if (logEntry.result.image_url) {
                    html += `
                        <img src="${logEntry.result.image_url}" class="result-media" alt="Generated Image">
                        <a href="${logEntry.result.image_url}" target="_blank" class="result-url">${logEntry.result.image_url}</a>
                    `;
                }
                if (logEntry.result.video_url) {
                    html += `
                        <video src="${logEntry.result.video_url}" class="result-media" controls></video>
                        <a href="${logEntry.result.video_url}" target="_blank" class="result-url">${logEntry.result.video_url}</a>
                    `;
                }
                if (logEntry.result.all_images && logEntry.result.all_images.length > 1) {
                    html += `<p style="margin-top: 10px; color: var(--text-secondary);">+ ${logEntry.result.all_images.length - 1} more images</p>`;
                }
            }

            if (logEntry.error) {
                html += `<p style="color: var(--error);">Error: ${logEntry.error}</p>`;
            }

            html += '</div>';
        });

        if (html === '') {
            html = '<p class="empty-state">No results to display</p>';
        }

        content.innerHTML = html;
        modal.classList.add('open');
    }

    closeResultsModal() {
        document.getElementById('results-modal').classList.remove('open');
    }

    async saveWorkflow() {
        const name = document.getElementById('workflow-name').value || 'Untitled Workflow';

        try {
            const response = await fetch('/api/workflow', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: name,
                    nodes: this.nodes,
                    connections: this.connections
                })
            });

            const result = await response.json();

            if (result.success) {
                alert('Workflow saved successfully!');
            }
        } catch (error) {
            alert('Failed to save workflow: ' + error.message);
        }
    }

    clearWorkflow() {
        if (confirm('Are you sure you want to clear the workflow? This cannot be undone.')) {
            this.nodes = [];
            this.connections = [];
            this.selectedNode = null;
            this.nodeIdCounter = 0;

            document.getElementById('nodes-layer').innerHTML = '';
            document.getElementById('connections-svg').innerHTML = '';
            this.closePropertiesPanel();
        }
    }

    // Library Methods
    openLibrary() {
        document.getElementById('library-modal').classList.add('open');
        this.loadLibrary();
    }

    closeLibrary() {
        document.getElementById('library-modal').classList.remove('open');
    }

    async loadLibrary() {
        const content = document.getElementById('library-content');
        content.innerHTML = '<p class="empty-state">Loading...</p>';

        try {
            const response = await fetch('/api/library');
            const data = await response.json();

            if (data.success) {
                this.libraryItems = data.items;
                this.renderLibrary(data.items);
            } else {
                content.innerHTML = '<p class="empty-state">Failed to load library</p>';
            }
        } catch (error) {
            content.innerHTML = `<p class="empty-state">Error: ${error.message}</p>`;
        }
    }

    renderLibrary(items) {
        const content = document.getElementById('library-content');

        if (items.length === 0) {
            content.innerHTML = '<p class="empty-state">No media files yet. Generate some images or videos!</p>';
            return;
        }

        let html = '';
        items.forEach(item => {
            // Prefer local file if available, otherwise use remote URL
            const mediaUrl = item.local_file ? `/media/${item.local_file}` : item.url;
            const hasLocal = item.local_file ? true : false;

            const mediaHtml = item.type === 'video'
                ? `<video src="${mediaUrl}" class="library-item-media" muted></video>`
                : `<img src="${mediaUrl}" class="library-item-media" alt="${item.name}">`;

            const sourceLabel = item.source === 'upload' ? 'Uploaded' : 'Generated';
            const sourceClass = item.source === 'upload' ? 'source-upload' : 'source-generated';
            const localBadge = hasLocal ? '<span class="local-badge" title="Saved locally">Local</span>' : '<span class="downloading-badge" title="Downloading...">Syncing</span>';

            html += `
                <div class="library-item" data-type="${item.type}" data-source="${item.source}">
                    ${mediaHtml}
                    <div class="library-item-info">
                        <span class="library-item-name" title="${item.name}">${item.name}</span>
                        <div class="library-item-meta">
                            <span class="library-item-source ${sourceClass}">${sourceLabel}</span>
                            ${localBadge}
                        </div>
                    </div>
                    <div class="library-item-actions">
                        <button class="btn btn-sm btn-primary" onclick="workflowBuilder.useLibraryItem('${item.url}', '${item.type}')">Use</button>
                        <button class="btn btn-sm btn-secondary" onclick="workflowBuilder.copyToClipboard('${item.url}')">Copy URL</button>
                        <button class="btn btn-sm btn-danger" onclick="workflowBuilder.deleteLibraryItem('${item.id}')">Delete</button>
                    </div>
                </div>
            `;
        });

        content.innerHTML = html;

        // Add hover preview for videos
        content.querySelectorAll('.library-item video').forEach(video => {
            video.parentElement.addEventListener('mouseenter', () => video.play());
            video.parentElement.addEventListener('mouseleave', () => {
                video.pause();
                video.currentTime = 0;
            });
        });
    }

    filterLibrary(filter) {
        // Update active button
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.filter === filter);
        });

        if (!this.libraryItems) return;

        let filtered = this.libraryItems;

        if (filter === 'image') {
            filtered = this.libraryItems.filter(item => item.type === 'image');
        } else if (filter === 'video') {
            filtered = this.libraryItems.filter(item => item.type === 'video');
        } else if (filter === 'upload') {
            filtered = this.libraryItems.filter(item => item.source === 'upload');
        } else if (filter === 'generated') {
            filtered = this.libraryItems.filter(item => item.source !== 'upload');
        }

        this.renderLibrary(filtered);
    }

    useLibraryItem(url, type) {
        if (this.selectedNode) {
            // Set the URL in the selected node's params
            if (type === 'image') {
                this.selectedNode.data.params['image_url'] = url;
            } else if (type === 'video') {
                this.selectedNode.data.params['video_url'] = url;
            }

            // Update the properties panel if open
            this.openPropertiesPanel(this.selectedNode);

            alert(`${type === 'image' ? 'Image' : 'Video'} URL applied to selected node!`);
        } else {
            // Copy to clipboard if no node selected
            this.copyToClipboard(url);
            alert('No node selected. URL copied to clipboard instead.');
        }
        this.closeLibrary();
    }

    copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            // Show brief notification
            const notification = document.createElement('div');
            notification.className = 'copy-notification';
            notification.textContent = 'Copied to clipboard!';
            document.body.appendChild(notification);
            setTimeout(() => notification.remove(), 2000);
        }).catch(err => {
            console.error('Failed to copy:', err);
            alert('Failed to copy URL');
        });
    }

    async deleteLibraryItem(itemId) {
        if (!confirm('Are you sure you want to delete this item?')) return;

        try {
            const response = await fetch(`/api/library/${itemId}`, {
                method: 'DELETE'
            });

            const data = await response.json();

            if (data.success) {
                this.loadLibrary();
            } else {
                alert('Failed to delete item: ' + data.error);
            }
        } catch (error) {
            alert('Error deleting item: ' + error.message);
        }
    }

    async clearLibrary() {
        if (!confirm('Are you sure you want to clear ALL items from the library? This cannot be undone.')) return;

        try {
            const response = await fetch('/api/library/clear', {
                method: 'POST'
            });

            const data = await response.json();

            if (data.success) {
                this.loadLibrary();
            } else {
                alert('Failed to clear library: ' + data.error);
            }
        } catch (error) {
            alert('Error clearing library: ' + error.message);
        }
    }
}

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    window.workflowBuilder = new WorkflowBuilder();
});
