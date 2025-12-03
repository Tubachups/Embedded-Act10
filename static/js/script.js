let captureCount = 0;
let voiceControlActive = false;

async function capturePhoto() {
  const name = document.getElementById('personName').value.trim();
  if (!name) {
    showStatus('Please enter a name', 'error');
    return;
  }
  
  // Update voice control name
  updateVoiceName(name);
  
  try {
    const response = await fetch('/capture', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name })
    });
    const data = await response.json();
    
    if (data.success) {
      captureCount = data.count;
      document.getElementById('photoCount').textContent = `Photos: ${captureCount}`;
      showStatus(data.message, 'success');
      showVoiceNotification(`📸 ${data.message}`);
    } else {
      showStatus(data.message, 'error');
    }
  } catch (error) {
    showStatus('Error capturing photo', 'error');
  }
}

async function trainModel() {
  showStatus('Training... This may take a while.', 'success');
  showVoiceNotification('🧠 Training model...');
  
  try {
    const response = await fetch('/train', { method: 'POST' });
    const data = await response.json();
    showStatus(data.message, data.success ? 'success' : 'error');
    showVoiceNotification(data.success ? '✅ Training complete!' : '❌ Training failed');
  } catch (error) {
    showStatus('Error training model', 'error');
  }
}

function showStatus(message, type) {
  const status = document.getElementById('status');
  status.textContent = message;
  status.className = type;
}

// Voice Control Functions
async function toggleVoiceControl() {
  if (voiceControlActive) {
    await stopVoiceControl();
  } else {
    await startVoiceControl();
  }
}

async function startVoiceControl() {
  try {
    // First, set the current name for voice capture
    const name = document.getElementById('personName').value.trim();
    if (name) {
      await updateVoiceName(name);
    }
    
    const response = await fetch('/voice/start', { method: 'POST' });
    const data = await response.json();
    
    if (data.success) {
      voiceControlActive = true;
      updateVoiceUI(true);
      showVoiceNotification('🎤 Voice control activated');
    } else {
      showStatus(data.message, 'error');
    }
  } catch (error) {
    showStatus('Error starting voice control', 'error');
  }
}

async function stopVoiceControl() {
  try {
    const response = await fetch('/voice/stop', { method: 'POST' });
    const data = await response.json();
    
    voiceControlActive = false;
    updateVoiceUI(false);
    showVoiceNotification('🔇 Voice control deactivated');
  } catch (error) {
    showStatus('Error stopping voice control', 'error');
  }
}

async function updateVoiceName(name) {
  try {
    await fetch('/voice/set_name', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name })
    });
  } catch (error) {
    console.error('Error updating voice name:', error);
  }
}

function updateVoiceUI(active) {
  const indicator = document.getElementById('voiceIndicator');
  const statusText = document.getElementById('voiceStatusText');
  const toggleBtn = document.getElementById('voiceToggleBtn');
  
  if (active) {
    indicator.className = 'voice-indicator active';
    statusText.textContent = 'Listening for commands...';
    toggleBtn.textContent = '🔇 Disable Voice Control';
    toggleBtn.classList.add('voice-active');
  } else {
    indicator.className = 'voice-indicator';
    statusText.textContent = 'Voice control inactive';
    toggleBtn.textContent = '🎤 Enable Voice Control';
    toggleBtn.classList.remove('voice-active');
  }
}

function showVoiceNotification(message) {
  const notification = document.getElementById('voiceNotification');
  const text = document.getElementById('voiceNotificationText');
  
  text.textContent = message;
  notification.classList.add('show');
  
  setTimeout(() => {
    notification.classList.remove('show');
  }, 3000);
}

async function checkVoiceCommands() {
  if (!voiceControlActive) return;
  
  try {
    const response = await fetch('/voice/commands');
    const data = await response.json();
    
    for (const cmd of data.commands) {
      handleVoiceCommand(cmd);
    }
  } catch (error) {
    console.error('Error checking voice commands:', error);
  }
}

function handleVoiceCommand(cmd) {
  const lastCmd = document.getElementById('lastVoiceCommand');
  lastCmd.innerHTML = `<em>Last command: "${cmd.raw_text}"</em>`;
  
  switch (cmd.command) {
    case 'capture':
      showVoiceNotification(`🎤 Voice: "${cmd.raw_text}"`);
      capturePhoto();
      break;
    case 'train':
      showVoiceNotification(`🎤 Voice: "${cmd.raw_text}"`);
      trainModel();
      break;
    case 'status':
      showVoiceNotification(`🎤 Checking status...`);
      announceStatus();
      break;
    case 'stop':
      voiceControlActive = false;
      updateVoiceUI(false);
      showVoiceNotification('🔇 Voice control stopped');
      break;
    case 'start':
      voiceControlActive = true;
      updateVoiceUI(true);
      showVoiceNotification('🎤 Voice control resumed');
      break;
  }
}

async function announceStatus() {
  try {
    const response = await fetch('/status');
    const data = await response.json();
    
    let message = '';
    if (data.unknown_count > 0) {
      message = `⚠️ ${data.unknown_count} unknown face(s) detected!`;
    } else if (data.known_faces.length > 0) {
      const unique = [...new Set(data.known_faces)];
      message = `✅ Recognized: ${unique.join(', ')}`;
    } else {
      message = 'No faces currently detected';
    }
    
    showVoiceNotification(message);
  } catch (error) {
    console.error('Error getting status:', error);
  }
}

// Update detected faces display
async function updateFacesDisplay() {
  try {
    const response = await fetch('/faces');
    const data = await response.json();
    
    const facesGrid = document.getElementById('facesGrid');
    const faceCount = document.getElementById('faceCount');
    
    const totalFaces = data.faces.length;
    faceCount.textContent = `${totalFaces} face${totalFaces !== 1 ? 's' : ''}`;
    
    if (totalFaces === 0) {
      facesGrid.innerHTML = `
        <div class="no-faces">
          <span class="no-faces-icon">👁️</span>
          <p>No faces detected</p>
        </div>
      `;
      return;
    }
    
    let html = '';
    data.faces.forEach((face, index) => {
      const isRecognized = face.name !== 'Unknown';
      const statusClass = isRecognized ? 'recognized' : 'unknown';
      const confidence = face.confidence || 0;
      const confidenceLevel = confidence > 70 ? 'high' : confidence > 40 ? 'medium' : 'low';
      
      html += `
        <div class="face-card ${statusClass}">
          <div class="face-info">
            <span class="face-status-icon">${isRecognized ? '✓' : '?'}</span>
            <p class="face-name">${face.name}</p>
            ${isRecognized ? `
              <p class="face-confidence">${confidence.toFixed(1)}% confidence</p>
              <div class="confidence-bar">
                <div class="confidence-fill ${confidenceLevel}" style="width: ${confidence}%"></div>
              </div>
            ` : `
              <p class="face-confidence">Unrecognized person</p>
            `}
          </div>
        </div>
      `;
    });
    
    facesGrid.innerHTML = html;
    
  } catch (error) {
    console.error('Error fetching faces:', error);
  }
}

// Poll for detection status
async function updateDetectionStatus() {
  try {
    const response = await fetch('/status');
    const data = await response.json();
    
    const alertPanel = document.getElementById('alertPanel');
    const alertMessage = document.getElementById('alertMessage');
    const detectionStatus = document.getElementById('detectionStatus');
    
    let statusHtml = '';
    
    if (data.unknown_count > 0) {
      alertPanel.className = 'alert';
      alertMessage.textContent = `${data.unknown_count} unknown face(s) detected! Buzzer activated.`;
      statusHtml += `<span class="detection-badge badge-unknown">⚠️ ${data.unknown_count} Unknown</span> `;
    } else {
      alertPanel.className = '';
    }
    
    if (data.known_faces.length > 0) {
      const uniqueFaces = [...new Set(data.known_faces)];
      uniqueFaces.forEach(name => {
        statusHtml += `<span class="detection-badge badge-known">✓ ${name}</span> `;
      });
    }
    
    if (data.known_faces.length === 0 && data.unknown_count === 0) {
      statusHtml = '<span style="color: #6b7280;">No faces detected</span>';
    }
    
    detectionStatus.innerHTML = statusHtml;
    
  } catch (error) {
    console.error('Error fetching status:', error);
  }
}

// Update voice control status periodically
async function updateVoiceStatus() {
  try {
    const response = await fetch('/voice/status');
    const data = await response.json();
    
    if (data.listening !== voiceControlActive) {
      voiceControlActive = data.listening;
      updateVoiceUI(voiceControlActive);
    }
  } catch (error) {
    console.error('Error fetching voice status:', error);
  }
}

// Update name for voice capture when input changes
document.addEventListener('DOMContentLoaded', () => {
  const nameInput = document.getElementById('personName');
  nameInput.addEventListener('change', () => {
    const name = nameInput.value.trim();
    if (name) {
      updateVoiceName(name);
    }
  });
});

// Update status every 500ms
setInterval(updateDetectionStatus, 500);

// Update faces display every 500ms
setInterval(updateFacesDisplay, 500);

// Check for voice commands every 300ms
setInterval(checkVoiceCommands, 300);

// Update voice status every 2 seconds
setInterval(updateVoiceStatus, 2000);

// Keyboard shortcut: Space to capture
document.addEventListener('keydown', (e) => {
  if (e.code === 'Space' && document.activeElement.tagName !== 'INPUT') {
    e.preventDefault();
    capturePhoto();
  }
  // V key to toggle voice control
  if (e.code === 'KeyV' && document.activeElement.tagName !== 'INPUT') {
    e.preventDefault();
    toggleVoiceControl();
  }
});