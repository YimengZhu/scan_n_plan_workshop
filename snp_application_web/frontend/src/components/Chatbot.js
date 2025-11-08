import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import './Chatbot.css';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function Chatbot() {
  const [messages, setMessages] = useState([
    {
      type: 'bot',
      text: 'Hello! I\'m the SNP robot assistant. You can give me commands like:\n- "scan" - Generate scan motion plan\n- "plan tool path" - Generate tool paths\n- "plan motion" - Generate motion plan\n- "execute motion" - Execute the motion plan\n\nHow can I help you?'
    }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = {
      type: 'user',
      text: input
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await axios.post(`${API_BASE_URL}/api/command`, {
        command: input
      });

      const botMessage = {
        type: 'bot',
        text: response.data.success 
          ? `✓ ${response.data.message}`
          : `✗ ${response.data.message}`
      };

      setMessages(prev => [...prev, botMessage]);
    } catch (error) {
      const botMessage = {
        type: 'bot',
        text: `✗ Error: ${error.response?.data?.message || error.message || 'Unknown error'}`
      };
      setMessages(prev => [...prev, botMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const quickCommands = [
    { label: 'Scan', command: 'scan' },
    { label: 'Plan Tool Path', command: 'plan tool path' },
    { label: 'Plan Motion', command: 'plan motion' },
    { label: 'Execute Motion', command: 'execute motion' },
    { label: 'Enable Robot', command: 'enable robot' },
    { label: 'Disable Robot', command: 'disable robot' },
  ];

  const handleQuickCommand = (command) => {
    setInput(command);
  };

  return (
    <div className="chatbot">
      <div className="chatbot-header">
        <h2>RoboBrain</h2>
        <div className="connection-status">
          <span className="status-dot connected"></span>
          <span>Connected</span>
        </div>
      </div>
      
      <div className="quick-commands">
        <p className="quick-commands-prompt">You can tell RoboBrain such as:</p>
        <div className="quick-commands-buttons">
          {quickCommands.map((cmd, index) => (
            <button
              key={index}
              className="quick-command-btn"
              onClick={() => handleQuickCommand(cmd.command)}
              disabled={isLoading}
            >
              {cmd.label}
            </button>
          ))}
        </div>
      </div>

      <div className="messages-container">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.type}`}>
            <div className="message-content">
              {msg.text.split('\n').map((line, i) => (
                <React.Fragment key={i}>
                  {line}
                  {i < msg.text.split('\n').length - 1 && <br />}
                </React.Fragment>
              ))}
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="message bot">
            <div className="message-content">
              <span className="typing-indicator">...</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSend}>
        <input
          type="text"
          className="message-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a command..."
          disabled={isLoading}
        />
        <button
          type="submit"
          className="send-button"
          disabled={!input.trim() || isLoading}
        >
          Send
        </button>
      </form>
    </div>
  );
}

export default Chatbot;

