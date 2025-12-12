// Voice Calculator Agent - Frontend JavaScript

class VoiceCalculatorApp {
    constructor() {
        this.apiBase = '/api';
        this.recognition = null;
        this.isRecording = false;

        this.initElements();
        this.initEventListeners();
        this.initSpeechRecognition();
        this.loadLedger();
    }

    initElements() {
        this.conversationEl = document.getElementById('conversation');
        this.messageInput = document.getElementById('messageInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.voiceBtn = document.getElementById('voiceBtn');
        this.voiceStatus = document.getElementById('voiceStatus');
        this.ledgerEl = document.getElementById('ledger');
        this.clearLedgerBtn = document.getElementById('clearLedgerBtn');
        this.auditBtn = document.getElementById('auditBtn');
        this.resetBtn = document.getElementById('resetBtn');
    }

    initEventListeners() {
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.sendMessage();
        });
        this.voiceBtn.addEventListener('click', () => this.toggleRecording());
        this.clearLedgerBtn.addEventListener('click', () => this.clearLedger());
        this.auditBtn.addEventListener('click', () => this.showAuditTrail());
        this.resetBtn.addEventListener('click', () => this.resetSession());
    }

    initSpeechRecognition() {
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.recognition = new SpeechRecognition();
            this.recognition.continuous = false;
            this.recognition.interimResults = false;
            this.recognition.lang = 'en-US';

            this.recognition.onstart = () => {
                this.isRecording = true;
                this.voiceBtn.classList.add('recording');
                this.voiceStatus.textContent = 'Listening...';
            };

            this.recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                this.messageInput.value = transcript;
                this.voiceStatus.textContent = `Heard: "${transcript}"`;
                setTimeout(() => this.sendMessage(), 500);
            };

            this.recognition.onerror = (event) => {
                console.error('Speech recognition error:', event.error);
                this.voiceStatus.textContent = `Error: ${event.error}`;
                this.isRecording = false;
                this.voiceBtn.classList.remove('recording');
            };

            this.recognition.onend = () => {
                this.isRecording = false;
                this.voiceBtn.classList.remove('recording');
                if (!this.voiceStatus.textContent.startsWith('Heard:')) {
                    this.voiceStatus.textContent = '';
                }
            };
        } else {
            this.voiceBtn.disabled = true;
            this.voiceStatus.textContent = 'Voice input not supported in this browser';
        }
    }

    toggleRecording() {
        if (!this.recognition) return;

        if (this.isRecording) {
            this.recognition.stop();
        } else {
            this.recognition.start();
        }
    }

    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message) return;

        // Display user message
        this.addMessage(message, 'user');
        this.messageInput.value = '';
        this.voiceStatus.textContent = '';

        // Disable input while processing
        this.setInputEnabled(false);

        try {
            const response = await fetch(`${this.apiBase}/message`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message }),
            });

            const data = await response.json();

            // Display agent response
            this.addMessage(data.response, 'agent');

            // Update ledger
            this.updateLedger(data.ledger_state);

        } catch (error) {
            console.error('Error sending message:', error);
            this.addMessage('Sorry, I encountered an error processing your request.', 'agent');
        } finally {
            this.setInputEnabled(true);
            this.messageInput.focus();
        }
    }

    addMessage(content, type) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = content;

        messageDiv.appendChild(contentDiv);
        this.conversationEl.appendChild(messageDiv);

        // Scroll to bottom
        this.conversationEl.scrollTop = this.conversationEl.scrollHeight;
    }

    async loadLedger() {
        try {
            const response = await fetch(`${this.apiBase}/ledger`);
            const data = await response.json();
            this.updateLedger(data);
        } catch (error) {
            console.error('Error loading ledger:', error);
        }
    }

    updateLedger(ledgerState) {
        const variables = ledgerState.variables || {};
        const count = Object.keys(variables).length;

        if (count === 0) {
            this.ledgerEl.innerHTML = '<p class="empty-state">No variables stored yet</p>';
        } else {
            this.ledgerEl.innerHTML = '';
            for (const [name, value] of Object.entries(variables)) {
                const itemDiv = document.createElement('div');
                itemDiv.className = 'ledger-item';

                const nameSpan = document.createElement('span');
                nameSpan.className = 'ledger-name';
                nameSpan.textContent = name;

                const valueSpan = document.createElement('span');
                valueSpan.className = 'ledger-value';
                valueSpan.textContent = value;

                itemDiv.appendChild(nameSpan);
                itemDiv.appendChild(valueSpan);
                this.ledgerEl.appendChild(itemDiv);
            }
        }
    }

    async clearLedger() {
        if (!confirm('Are you sure you want to clear all variables?')) {
            return;
        }

        try {
            await fetch(`${this.apiBase}/ledger/clear`, {
                method: 'POST',
            });

            this.updateLedger({ variables: {} });
            this.addMessage('Ledger cleared successfully.', 'system');
        } catch (error) {
            console.error('Error clearing ledger:', error);
            alert('Failed to clear ledger');
        }
    }

    async showAuditTrail() {
        try {
            const response = await fetch(`${this.apiBase}/audit`);
            const data = await response.json();

            if (data.success && data.trace) {
                const traceText = data.trace.join('\n');
                this.addMessage(`Audit Trail:\n${traceText}`, 'system');
            } else {
                this.addMessage(data.message || 'No audit trail available.', 'system');
            }
        } catch (error) {
            console.error('Error fetching audit trail:', error);
            alert('Failed to fetch audit trail');
        }
    }

    async resetSession() {
        if (!confirm('Are you sure you want to reset the session? This will clear all data.')) {
            return;
        }

        try {
            await fetch(`${this.apiBase}/session/reset`, {
                method: 'POST',
            });

            // Clear UI
            this.conversationEl.innerHTML = '';
            this.addMessage('Session reset successfully. Starting fresh!', 'system');
            this.updateLedger({ variables: {} });
        } catch (error) {
            console.error('Error resetting session:', error);
            alert('Failed to reset session');
        }
    }

    setInputEnabled(enabled) {
        this.messageInput.disabled = !enabled;
        this.sendBtn.disabled = !enabled;
        this.voiceBtn.disabled = !enabled && this.recognition;

        if (enabled) {
            this.sendBtn.textContent = 'Send';
        } else {
            this.sendBtn.innerHTML = '<div class="loading"></div>';
        }
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new VoiceCalculatorApp();
});
