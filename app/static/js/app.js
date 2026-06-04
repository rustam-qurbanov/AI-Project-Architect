// MasterAI Frontend Controller

// UI Elements
const tabBtns = document.querySelectorAll('.tab-btn');
const tabPanes = document.querySelectorAll('.tab-pane');
const targetPathInput = document.getElementById('target-path');
const btnGenerate = document.getElementById('btn-generate');
const connectionStatus = document.getElementById('connection-status');
const statusPulse = document.querySelector('.status-pulse');
const chatMessages = document.getElementById('chat-messages');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const btnSend = document.getElementById('btn-send');
const skillsList = document.getElementById('skills-list');
const agentsList = document.getElementById('agents-list');
const consoleOutput = document.getElementById('console-output');
const thoughtsArea = document.getElementById('thoughts-area');
const thoughtsContent = document.getElementById('thoughts-content');
const thoughtsChevron = document.getElementById('thoughts-chevron');

// Modal Elements
const agentModal = document.getElementById('agent-modal');
const modalAgentName = document.getElementById('modal-agent-name');
const modalAgentDesc = document.getElementById('modal-agent-desc');
const modalAgentPrompt = document.getElementById('modal-agent-prompt');
const customStackInput = document.getElementById('custom-stack-input');
const customTargetDir = document.getElementById('custom-target-dir');
let activeAgentSlug = null;

let socket = null;
let currentAgentMsg = null;
let rawAgentResponseText = "";
let fatalErrorOccurred = false;

// 1. Workspace Tab Switching Logic
function switchTab(tabId) {
    tabBtns.forEach(btn => {
        if (btn.getAttribute('data-tab') === tabId) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    tabPanes.forEach(pane => {
        if (pane.id === tabId) {
            pane.classList.add('active');
        } else {
            pane.classList.remove('active');
        }
    });
}

tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        switchTab(btn.getAttribute('data-tab'));
    });
});

// 2. Toggle Thoughts / Reasoning drawer
function toggleThoughts() {
    thoughtsArea.classList.toggle('collapsed');
}

// Toggle detail content for modules
window.toggleModuleDetails = function(detailId) {
    const detailsDiv = document.getElementById(detailId);
    if (!detailsDiv) return;
    
    detailsDiv.classList.toggle('hidden');
    
    // Find parent button and rotate chevron icon
    const btn = detailsDiv.previousElementSibling;
    if (btn && btn.tagName === 'BUTTON') {
        const svg = btn.querySelector('svg');
        if (svg) {
            if (detailsDiv.classList.contains('hidden')) {
                svg.style.transform = 'rotate(0deg)';
            } else {
                svg.style.transform = 'rotate(180deg)';
            }
        }
    }
};

// 3. Helper to append logs to Console
function appendConsoleLog(message, type = 'info') {
    const timestamp = new Date().toLocaleTimeString();
    let prefix = `[${timestamp}] [INFO]`;
    if (type === 'error') prefix = `[${timestamp}] [ERROR]`;
    if (type === 'success') prefix = `[${timestamp}] [SUCCESS]`;
    
    consoleOutput.innerHTML += `\n${prefix} ${message}`;
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

// 4. WebSocket setup
function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/chat`;
    
    socket = new WebSocket(wsUrl);
    
    socket.onopen = () => {
        connectionStatus.textContent = "Connected";
        statusPulse.classList.add('connected');
        chatInput.removeAttribute('disabled');
        btnSend.removeAttribute('disabled');
        appendConsoleLog("WebSocket connection established. Scanning local environments...", "success");
    };
    
    socket.onclose = () => {
        connectionStatus.textContent = "Disconnected";
        statusPulse.classList.remove('connected');
        chatInput.setAttribute('disabled', 'true');
        btnSend.setAttribute('disabled', 'true');
        if (fatalErrorOccurred) {
            appendConsoleLog("Connection terminated due to configuration error.", "error");
            return;
        }
        appendConsoleLog("WebSocket connection closed. Retrying in 5 seconds...", "error");
        setTimeout(connectWebSocket, 5000);
    };
    
    socket.onerror = (error) => {
        console.error("WebSocket error:", error);
    };
    
    socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        switch(data.type) {
            case 'system':
                appendConsoleLog(data.content, "success");
                if (data.skills) populateSkills(data.skills);
                if (data.agents) populateAgents(data.agents);
                break;
                
            case 'thought':
                // Show thoughts drawer and populate content
                thoughtsArea.classList.remove('hidden');
                thoughtsContent.innerHTML += data.content;
                thoughtsContent.scrollTop = thoughtsContent.scrollHeight;
                break;
                
            case 'content':
                if (!currentAgentMsg) {
                    currentAgentMsg = document.createElement('div');
                    currentAgentMsg.className = 'message agent';
                    currentAgentMsg.innerHTML = `<div class="msg-content"></div>`;
                    chatMessages.appendChild(currentAgentMsg);
                    rawAgentResponseText = "";
                }
                
                rawAgentResponseText += data.content;
                // Render content (raw markdown processing)
                currentAgentMsg.querySelector('.msg-content').innerHTML = parseMarkdown(rawAgentResponseText);
                chatMessages.scrollTop = chatMessages.scrollHeight;
                break;
                
            case 'tool_start':
                appendConsoleLog(`Executing tool ${data.name} with params: ${JSON.stringify(data.arguments)}`);
                break;
                
            case 'tool_end':
                appendConsoleLog(`Tool execution completed. Result summary: ${data.result.substring(0, 150)}...`, "success");
                break;
                
            case 'error':
                appendConsoleLog(data.content, "error");
                showErrorMessage(data.content);
                if (data.content.includes("GEMINI_API_KEY") || data.content.includes("API key")) {
                    fatalErrorOccurred = true;
                }
                if (!fatalErrorOccurred) {
                    chatInput.removeAttribute('disabled');
                    btnSend.removeAttribute('disabled');
                    chatInput.focus();
                }
                break;
                
            case 'done':
                // Finalize response rendering
                if (currentAgentMsg) {
                    currentAgentMsg.querySelector('.msg-content').innerHTML = parseMarkdown(rawAgentResponseText);
                }
                
                // Extract and render Mermaid diagram if present
                const mermaidDiagram = extractMermaidCode(rawAgentResponseText);
                if (mermaidDiagram) {
                    renderMermaidGraph(mermaidDiagram);
                }
                
                // Re-enable interface
                chatInput.removeAttribute('disabled');
                btnSend.removeAttribute('disabled');
                chatInput.focus();
                
                currentAgentMsg = null;
                rawAgentResponseText = "";
                break;
        }
    };
}

// 5. Populate scanned available skills
function populateSkills(skills) {
    if (!skills || skills.length === 0) {
        skillsList.innerHTML = '<div class="skill-placeholder">No plugins or skills detected.</div>';
        return;
    }
    
    skillsList.innerHTML = '';
    skills.forEach(skill => {
        const card = document.createElement('div');
        card.className = 'skill-card';
        card.innerHTML = `
            <h3>${escapeHtml(skill.name)}</h3>
            <p>${escapeHtml(skill.description)}</p>
            <div class="skill-path-badge">${escapeHtml(skill.path)}</div>
        `;
        skillsList.appendChild(card);
    });
}

// 5.b. Populate scanned available agents
function populateAgents(agents) {
    if (!agents || agents.length === 0) {
        agentsList.innerHTML = '<div class="agent-placeholder">No agent templates detected.</div>';
        return;
    }
    
    agentsList.innerHTML = '';
    agents.forEach(agent => {
        const card = document.createElement('div');
        card.className = 'agent-card';
        card.onclick = () => openAgentModal(agent);
        card.innerHTML = `
            <h4>${escapeHtml(agent.name)}</h4>
            <p>${escapeHtml(agent.description)}</p>
            <span class="agent-badge">${escapeHtml(agent.default_stack)}</span>
            <div class="agent-card-footer">
                <button class="agent-action-btn">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                    Customize & Deploy
                </button>
            </div>
        `;
        agentsList.appendChild(card);
    });
}

// 5.c. Customize Agent Modal Operations
window.openAgentModal = function(agent) {
    activeAgentSlug = agent.slug;
    modalAgentName.textContent = `Customize & Deploy: ${agent.name}`;
    modalAgentDesc.textContent = agent.description;
    customStackInput.value = agent.default_stack;
    customTargetDir.value = targetPathInput.value.trim();
    modalAgentPrompt.textContent = agent.system_instructions;
    
    agentModal.classList.remove('hidden');
};

window.closeAgentModal = function() {
    agentModal.classList.add('hidden');
    activeAgentSlug = null;
};

window.deployAgent = function() {
    if (!activeAgentSlug) return;
    
    const stack = customStackInput.value.trim();
    const targetDir = customTargetDir.value.trim();
    
    if (!stack) {
        alert("Please enter a target technology stack.");
        return;
    }
    if (!targetDir) {
        alert("Please enter a workspace target directory.");
        return;
    }
    
    if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({
            type: "add_agent",
            slug: activeAgentSlug,
            target_dir: targetDir,
            stack: stack
        }));
        
        appendConsoleLog(`Deploying agent '${activeAgentSlug}' customized for '${stack}' inside workspace: ${targetDir}...`);
        closeAgentModal();
        const consoleTabBtn = document.querySelector('[data-chat-tab="chat-console-container"]');
        if (consoleTabBtn) consoleTabBtn.click();
    } else {
        alert("WebSocket is not connected. Please reload and try again.");
    }
};


// 6. Mermaid Visualizer
function renderMermaidGraph(diagramText) {
    const graphDiv = document.getElementById('mermaid-graph');
    graphDiv.className = 'mermaid';
    graphDiv.innerHTML = diagramText;
    graphDiv.removeAttribute('data-processed');
    
    try {
        mermaid.run({
            nodes: [graphDiv]
        });
        appendConsoleLog("Architecture diagram parsed and rendered successfully.", "success");
        switchTab('tab-architecture');
        btnGenerate.removeAttribute('disabled');
    } catch (e) {
        appendConsoleLog(`Mermaid parsing error: ${e.message}`, "error");
    }
}

function extractMermaidCode(text) {
    const match = text.match(/```mermaid([\s\S]*?)```/);
    return match ? match[1].trim() : null;
}

// 7. Input submission
chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    
    sendMessage(text);
});

function sendMessage(text) {
    // Append user message
    const userMsg = document.createElement('div');
    userMsg.className = 'message user';
    userMsg.innerHTML = `<div class="msg-content">${escapeHtml(text)}</div>`;
    chatMessages.appendChild(userMsg);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Clear and disable input
    chatInput.value = '';
    chatInput.setAttribute('disabled', 'true');
    btnSend.setAttribute('disabled', 'true');
    
    // Reset thoughts drawer for new turn
    thoughtsContent.innerHTML = '';
    thoughtsArea.classList.add('hidden');
    
    // Send via WebSocket
    socket.send(JSON.stringify({ prompt: text }));
}

// Quick chip suggestions
window.sendSuggestion = (promptText) => {
    if (chatInput.hasAttribute('disabled')) return;
    sendMessage(promptText);
};

// Scaffold generation trigger
btnGenerate.addEventListener('click', () => {
    const targetPath = targetPathInput.value.trim();
    if (!targetPath) {
        alert("Please specify a target directory path first.");
        return;
    }
    
    const enableMempalace = document.getElementById('enable-mempalace').checked;
    const enableRuflo = document.getElementById('enable-ruflo').checked;
    const enableWiki = document.getElementById('enable-wiki').checked;
    
    let optionsText = [];
    if (enableMempalace) optionsText.push("MemPalace (Local Semantic Memory)");
    if (enableRuflo) optionsText.push("Ruflo Swarm Engine");
    if (enableWiki) optionsText.push("Obsidian-Wiki (LLM Wiki Pattern)");
    
    const optionsStr = optionsText.length > 0 ? `Include the following modules: ${optionsText.join(', ')}.` : "Do not include MemPalace, Ruflo, or Obsidian-Wiki.";
    
    appendConsoleLog(`Requesting generation in target path: ${targetPath} with modules: ${optionsText.join(', ') || 'None'}`);
    sendMessage(`Generate the designed project structure inside directory: ${targetPath}. ${optionsStr}`);
});

// 8. Basic Custom Markdown Parser for Chat Messages
function parseMarkdown(text) {
    // Escape HTML to prevent injection, except codeblocks
    let html = text;
    
    // Convert code blocks
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, function(match, lang, code) {
        return `<pre><code class="language-${lang}">${escapeHtml(code.trim())}</code></pre>`;
    });
    
    // Convert inline code
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Convert headers
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    
    // Convert strong text
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    
    // Convert unordered lists
    html = html.replace(/^\s*-\s+(.*)$/gim, '<li>$1</li>');
    
    // Wrap lists in ul
    // A simple regex wrap for lists
    html = html.replace(/(<li>.*<\/li>)/g, '<ul>$1</ul>');
    // Clean up multiple consecutive ul tags
    html = html.replace(/<\/ul>\s*<ul>/g, '');

    // Convert line breaks to <br> for plain paragraphs
    html = html.replace(/\n/g, '<br>');
    // Clean up inside lists and code blocks
    html = html.replace(/<\/ul><br>/g, '</ul>');
    html = html.replace(/<\/pre><br>/g, '</pre>');
    html = html.replace(/<\/h3><br>/g, '</h3>');
    
    return html;
}

function showErrorMessage(errText) {
    const errMsg = document.createElement('div');
    errMsg.className = 'message system-msg';
    errMsg.innerHTML = `<div class="msg-content" style="border-left-color: var(--error); color: var(--error); background-color: rgba(244, 63, 94, 0.05);">
        <strong>Error:</strong> ${escapeHtml(errText)}
    </div>`;
    chatMessages.appendChild(errMsg);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(unsafe) {
    return unsafe
         .replace(/&/g, "&amp;")
         .replace(/</g, "&lt;")
         .replace(/>/g, "&gt;")
         .replace(/"/g, "&quot;")
         .replace(/'/g, "&#039;");
}

// Start WebSocket on load
connectWebSocket();

// Render initial Mermaid diagram when page is loaded
window.addEventListener('DOMContentLoaded', () => {
    try {
        const graphDiv = document.getElementById('mermaid-graph');
        if (graphDiv) {
            mermaid.run({
                nodes: [graphDiv]
            });
        }
    } catch (e) {
        console.error("Initial mermaid render failed:", e);
    }
});

// 9. Resize Splitter Drag-and-Drop Logic
(function() {
    const splitter = document.getElementById('resize-divider');
    const workspacePanel = document.querySelector('.workspace-panel');
    const chatPanel = document.querySelector('.chat-panel');

    if (splitter && workspacePanel && chatPanel) {
        let isDragging = false;
        
        // Initial defaults are loaded from style.css (67% / 33%)
        
        splitter.addEventListener('mousedown', (e) => {
            isDragging = true;
            splitter.classList.add('active');
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
            document.body.style.webkitUserSelect = 'none';
            e.preventDefault();
        });
        
        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            
            const containerWidth = window.innerWidth;
            const mouseX = e.clientX;
            
            // Constraints:
            // 1. Right panel (chat) cannot be more than 50% of the screen (Left panel >= 50%)
            const minLeftWidth = containerWidth * 0.5;
            
            // 2. Right panel (chat) cannot shrink below 300px (Left panel <= width - 300)
            const maxLeftWidth = containerWidth - 300;
            
            let newLeftWidth = mouseX;
            if (newLeftWidth < minLeftWidth) {
                newLeftWidth = minLeftWidth;
            } else if (newLeftWidth > maxLeftWidth) {
                newLeftWidth = maxLeftWidth;
            }
            
            // Convert to percentage for responsiveness
            const percentage = (newLeftWidth / containerWidth) * 100;
            workspacePanel.style.width = `${percentage}%`;
        });
        
        document.addEventListener('mouseup', () => {
            if (isDragging) {
                isDragging = false;
                splitter.classList.remove('active');
                document.body.style.cursor = 'default';
                document.body.style.userSelect = 'auto';
                document.body.style.webkitUserSelect = 'auto';
            }
        });
    }
})();

// 10. Toggle Left and Right Panels (IDE Layout Controls)
(function() {
    const btnToggleLeft = document.getElementById('btn-toggle-left');
    const btnToggleRight = document.getElementById('btn-toggle-right');
    const appContainer = document.querySelector('.app-container');
    const workspacePanel = document.querySelector('.workspace-panel');

    if (btnToggleLeft && btnToggleRight && appContainer && workspacePanel) {
        let lastWorkspaceWidth = '67%';
        
        btnToggleLeft.addEventListener('click', () => {
            const isLeftCollapsed = appContainer.classList.contains('left-collapsed');
            const isRightCollapsed = appContainer.classList.contains('right-collapsed');
            
            if (isLeftCollapsed) {
                // Open Left Panel
                appContainer.classList.remove('left-collapsed');
                btnToggleLeft.classList.add('active');
                workspacePanel.style.width = lastWorkspaceWidth;
            } else {
                // Can only close left if right is currently open
                if (!isRightCollapsed) {
                    // Save current width before closing
                    lastWorkspaceWidth = workspacePanel.style.width || '67%';
                    appContainer.classList.add('left-collapsed');
                    btnToggleLeft.classList.remove('active');
                }
            }
        });
        
        btnToggleRight.addEventListener('click', () => {
            const isLeftCollapsed = appContainer.classList.contains('left-collapsed');
            const isRightCollapsed = appContainer.classList.contains('right-collapsed');
            
            if (isRightCollapsed) {
                // Open Right Panel
                appContainer.classList.remove('right-collapsed');
                btnToggleRight.classList.add('active');
                workspacePanel.style.width = lastWorkspaceWidth;
            } else {
                // Can only close right if left is currently open
                if (!isLeftCollapsed) {
                    // Save current width before closing
                    lastWorkspaceWidth = workspacePanel.style.width || '67%';
                    appContainer.classList.add('right-collapsed');
                    btnToggleRight.classList.remove('active');
                }
            }
        });
    }
})();

// 11. Right Panel Chat & Console Tab Switching
(function() {
    const chatTabBtns = document.querySelectorAll('.chat-tab-btn');
    const chatTabPanes = document.querySelectorAll('.chat-tab-pane');

    if (chatTabBtns && chatTabPanes) {
        chatTabBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const targetTabId = btn.getAttribute('data-chat-tab');
                
                chatTabBtns.forEach(b => b.classList.remove('active'));
                chatTabPanes.forEach(pane => {
                    if (pane.id === targetTabId) {
                        pane.classList.add('active');
                    } else {
                        pane.classList.remove('active');
                    }
                });
                
                btn.classList.add('active');
            });
        });
    }
})();
