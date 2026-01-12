# Frontend Changes Documentation

## Overview
This document describes the frontend enhancements made to the Course Materials Assistant application.

## Changes Made

### 1. New Chat Button
**File: `frontend/index.html`**
- Added a "NEW CHAT" button at the top of the left sidebar
- Button features a "+" icon and clear labeling
- Positioned above the course stats section for easy access

**File: `frontend/script.js`**
- Implemented `handleNewChat()` function that:
  - Clears the current session ID to start fresh
  - Removes all messages from the chat display
  - Shows a welcome message
  - Clears the input field
  - Returns focus to the input for immediate use
- Added event listener for the new chat button

**File: `frontend/style.css`**
- Styled the button with:
  - Subtle hover effects (color change to primary color)
  - Uppercase typography with letter spacing
  - Flexbox layout with icon and text alignment
  - Focus states for accessibility
  - Consistent spacing and padding

### 2. Enhanced Source Citations
**File: `frontend/script.js`**
- Updated `addMessage()` function to handle new source format
- Sources are now objects with `text` and `link` properties (backwards compatible with string format)
- Each source is rendered as a clickable card with:
  - External link icon (SVG)
  - Source text
  - Target="_blank" for opening in new tab
  - Proper accessibility attributes (rel="noopener noreferrer")

**File: `frontend/style.css`**
- Redesigned source display:
  - Each source is now a card with border and background
  - Hover effects: border color change, background highlight, subtle slide animation
  - External link icon with smooth transform on hover
  - Better spacing between multiple sources (0.5rem gap)
  - Improved typography (0.875rem font size, proper line height)
  - Focus states with ring outline for keyboard navigation
  - Smooth transitions (0.2s ease) for all interactive elements

### 3. Dark/Light Theme Switcher
**File: `frontend/index.html`**
- Added a "THEME" toggle button in the sidebar below the New Chat button
- Button features sun/moon icons that change based on current theme
- Positioned for easy access to quickly switch between themes

**File: `frontend/script.js`**
- Implemented `initializeTheme()` function that:
  - Checks localStorage for saved theme preference
  - Falls back to system preference if no saved theme exists
  - Applies the theme on page load for instant theme application
- Implemented `toggleTheme()` function that:
  - Switches between light and dark themes
  - Saves the preference to localStorage for persistence
- Added system theme change listener that respects user's manual preference

**File: `frontend/style.css`**
- Created comprehensive theme system with CSS variables:
  - **Light Theme (default)**: Clean, bright interface with blue accents
  - **Dark Theme**: Dark mode with enhanced contrast and muted colors
- Theme-specific variables include:
  - Background colors (surface, hover states)
  - Text colors (primary, secondary)
  - Border and shadow colors
  - Message bubble colors
- Styled the theme toggle button with:
  - Icon rotation animation on hover (20deg)
  - Dynamic icon display (sun for light mode, moon for dark mode)
  - Consistent styling matching other sidebar buttons
  - Smooth transitions for theme changes

### 4. UI/UX Improvements
- **Spacing**: Improved padding and gaps throughout source display
- **Visual Hierarchy**: Sources are more prominent and easier to scan
- **Interactivity**: Clear visual feedback on hover and focus states
- **Theme Support**: Seamless light/dark mode switching with persistent preferences
- **Accessibility**:
  - Proper ARIA labels on new chat button and theme toggle
  - Keyboard-accessible focus states
  - Screen reader friendly link structure
- **Responsive Design**: All changes maintain responsive behavior

## Technical Details

### JavaScript Changes
```javascript
// New function to reset chat session
async function handleNewChat() {
    currentSessionId = null;
    chatMessages.innerHTML = '';
    addMessage('Welcome message...', 'assistant', null, true);
    chatInput.value = '';
    chatInput.focus();
}

// Theme initialization and switching
function initializeTheme() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme) {
        document.documentElement.setAttribute('data-theme', savedTheme);
    } else {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        const defaultTheme = prefersDark ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', defaultTheme);
        localStorage.setItem('theme', defaultTheme);
    }
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
}

// Enhanced source formatting with links
const formattedSources = sources.map(source => {
    // Handles both string (old) and object (new) formats
    // Creates clickable links with icons when URL available
});
```

### CSS Enhancements
- **New Chat Button**: Clean, minimal design with hover states
- **Theme Toggle Button**:
  - Icon rotation animation on hover
  - Conditional icon display using CSS selectors
  - Smooth color transitions
- **Theme Variables**:
  - Light theme: `--background: #f8fafc`, `--text-primary: #0f172a`
  - Dark theme: `--background: #0f172a`, `--text-primary: #f1f5f9`
  - Applied via `[data-theme="dark"]` attribute selector
- **Source Cards**:
  - Border: `1px solid var(--border-color)`
  - Hover: `border-color: var(--primary-color)`
  - Transform: `translateX(2px)` on hover
  - SVG icon with `transform: translateX(2px)` animation

### Cache Busting
- Updated CSS and JS versions from `?v=10` to `?v=11` in `index.html`

## User Benefits
1. **Easy Session Reset**: Users can quickly start a new conversation without refreshing
2. **Personalized Theme**: Choose between light and dark modes based on preference or environment
3. **Persistent Preferences**: Theme choice is saved and remembered across sessions
4. **System Integration**: Automatically detects system dark mode preference on first visit
5. **Clickable Sources**: Direct access to source materials with one click
6. **Better Visual Feedback**: Clear indication of interactive elements
7. **Improved Accessibility**: Keyboard navigation and screen reader support
8. **Professional Look**: Polished, modern UI with smooth interactions and theme transitions

## Files Modified
- `frontend/index.html` - Added new chat button, theme toggle button, and updated cache busting versions
- `frontend/script.js` - Implemented new chat functionality, theme switching logic, and enhanced source rendering
- `frontend/style.css` - Added theme variables, styled theme toggle and new chat buttons, and source cards with hover effects

## Backwards Compatibility
The source display enhancement maintains backwards compatibility:
- Still works with old string format sources
- Gracefully handles sources without links
- Falls back to plain text display when needed
