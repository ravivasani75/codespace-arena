export const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://127.0.0.1:8000';
export const WS_BASE_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8001';
export const AI_API_URL = process.env.REACT_APP_AI_API_URL || 'http://localhost:8002';

export const LANGUAGES = [
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'go', label: 'Go' }
];

export const DEFAULT_CODE = `# Welcome to CodeSpace Arena!
print("Hello, World!")

# Try some computation
for i in range(5):
    print(f"Number {i}: {i ** 2}")`;

export const EDITOR_OPTIONS = {
  minimap: { enabled: false },
  fontSize: 14,
  padding: { top: 10 }
};

export const USER_COLORS = [
  "#4ECDC4",  // Teal
  "#45B7D1",  // Blue
  "#96CEB4",  // Green
  "#FECA57",  // Yellow
  "#DDA0DD",  // Purple
];
