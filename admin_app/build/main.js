import React from './react-bridge.js';
import { createRoot } from './react-dom-bridge.js';
import App from './App.js';
createRoot(document.getElementById('root')).render(React.createElement(React.StrictMode, null,
    React.createElement(App, null)));
