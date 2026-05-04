const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const chatMessages = document.getElementById('chat-messages');
const eventList = document.getElementById('event-list');
const submitButton = chatForm.querySelector('button');

// Animation state
const packet = document.getElementById('data-packet');
let isAnimating = false;

// Connect to Event Hub via SSE
const eventSourceUrl = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1' 
    ? 'http://127.0.0.1:5000/stream' 
    : `${window.location.protocol}//${window.location.hostname}:5000/stream`;

const evtSource = new EventSource(eventSourceUrl);

evtSource.onmessage = function(event) {
    const data = JSON.parse(event.data);
    
    // Ignore keep-alive comments
    if (data.comment) return;
    
    logEvent(data);
    triggerAnimation(data.source, data.target);
    
    // If it's an async message meant for the UI Chat
    if (data.action === "Order Ready") {
        appendMessage('waiter', data.details);
    }
};

evtSource.onerror = function(err) {
    console.error("EventSource failed:", err);
};

// Handle Chat Submission
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const message = chatInput.value.trim();
    if (!message) return;

    // Add user message to UI
    appendMessage('user', message);
    chatInput.value = '';
    submitButton.disabled = true;

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        appendMessage('waiter', data.response);
    } catch (error) {
        appendMessage('waiter', "Sorry, I couldn't reach the kitchen.");
    } finally {
        submitButton.disabled = false;
        chatInput.focus();
    }
});

function appendMessage(sender, text) {
    const div = document.createElement('div');
    div.classList.add('message', `${sender}-message`);
    div.textContent = text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function logEvent(data) {
    const li = document.createElement('li');
    const time = new Date().toLocaleTimeString([], {hour12: false, hour: '2-digit', minute:'2-digit', second:'2-digit'});
    
    li.innerHTML = `
        <span class="time">[${time}]</span>
        <span class="action">${data.action}</span>
        <span class="details">${data.details}</span>
    `;
    eventList.appendChild(li);
    eventList.scrollTop = eventList.scrollHeight;
}

function triggerAnimation(source, target) {
    const sourceNode = document.getElementById(`node-${source}`);
    const targetNode = document.getElementById(`node-${target}`);
    
    if (!sourceNode || !targetNode) return;
    
    // Highlight nodes
    sourceNode.querySelector('.node').classList.add('active');
    setTimeout(() => {
        sourceNode.querySelector('.node').classList.remove('active');
        targetNode.querySelector('.node').classList.add('active');
        setTimeout(() => targetNode.querySelector('.node').classList.remove('active'), 500);
    }, 500);

    // Animate packet
    const sRect = sourceNode.getBoundingClientRect();
    const tRect = targetNode.getBoundingClientRect();
    
    // Canvas offset
    const canvas = document.querySelector('.network-canvas').getBoundingClientRect();
    
    const startX = sRect.left + sRect.width/2 - canvas.left;
    const startY = sRect.top + sRect.height/2 - canvas.top;
    
    const endX = tRect.left + tRect.width/2 - canvas.left;
    const endY = tRect.top + tRect.height/2 - canvas.top;
    
    packet.style.transition = 'none';
    packet.style.transform = `translate(${startX}px, ${startY}px)`;
    packet.classList.remove('hidden');
    
    // Force reflow
    void packet.offsetWidth;
    
    packet.style.transition = 'all 0.5s ease-in-out';
    packet.style.transform = `translate(${endX}px, ${endY}px)`;
    
    setTimeout(() => {
        packet.classList.add('hidden');
    }, 500);
}
