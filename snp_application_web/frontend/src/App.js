import React from 'react';
import './App.css';
import RobotVisualization from './components/RobotVisualization';
import Chatbot from './components/Chatbot';

function App() {
  return (
    <div className="App">
      <div className="App-content">
        <div className="visualization-panel">
          <RobotVisualization />
        </div>
        <div className="chatbot-panel">
          <Chatbot />
        </div>
      </div>
    </div>
  );
}

export default App;

