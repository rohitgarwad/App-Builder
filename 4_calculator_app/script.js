// Calculator script
// No imports; vanilla JS only.
(() => {
  // DOM elements
  const display = document.getElementById('display');
  const buttons = document.querySelectorAll('.btn');

  // Calculator state
  let calculatorState = {
    expression: '',
    lastInput: null,
  };

  // Helper: update the display field
  function updateDisplay(value) {
    display.value = value;
  }

  // Append a character to the current expression and refresh display
  function appendToExpression(char) {
    calculatorState.expression += char;
    updateDisplay(calculatorState.expression);
  }

  // Clear everything
  function clearAll() {
    calculatorState.expression = '';
    updateDisplay('0');
  }

  // Remove last character
  function backspace() {
    calculatorState.expression = calculatorState.expression.slice(0, -1);
    updateDisplay(calculatorState.expression || '0');
  }

  // Evaluate the arithmetic expression safely
  function evaluateExpression() {
    try {
      // Allow only numbers, decimal point, and basic operators
      const sanitized = calculatorState.expression.replace(/[^0-9.+\-*/]/g, '');
      // Use Function constructor to evaluate; wrapped in strict mode
      const result = Function('"use strict";return (' + sanitized + ')')();
      if (!isFinite(result)) {
        throw new Error('Division by zero');
      }
      updateDisplay(result);
      calculatorState.expression = String(result);
    } catch (e) {
      updateDisplay('Error');
      calculatorState.expression = '';
    }
  }

  // Visual feedback for button press
  function provideVisualFeedback(btn) {
    btn.classList.add('pressed');
    setTimeout(() => btn.classList.remove('pressed'), 150);
  }

  // Main click handler for virtual buttons
  function handleButtonClick(event) {
    const btn = event.currentTarget;
    const value = btn.dataset.value;
    switch (value) {
      case 'C':
        clearAll();
        break;
      case '⌫':
      case 'backspace': // HTML uses "backspace" as data-value
        backspace();
        break;
      case '=':
        evaluateExpression();
        break;
      default:
        appendToExpression(value);
    }
    provideVisualFeedback(btn);
  }

  // Attach click listeners to all buttons
  buttons.forEach(btn => btn.addEventListener('click', handleButtonClick));

  // Keyboard support – map physical keys to virtual button values
  document.addEventListener('keydown', e => {
    const keyMap = {
      'Enter': '=',
      'Backspace': '⌫',
      'Escape': 'C',
      '/': '/',
      '*': '*',
      '-': '-',
      '+': '+',
      '.': '.',
      ',': '.',
      '=': '=',
      // digits 0-9
      ...Array.from('0123456789').reduce((o, n) => (o[n] = n, o), {}),
    };
    const mapped = keyMap[e.key];
    if (mapped !== undefined) {
      const virtualBtn = document.querySelector(`.btn[data-value="${mapped}"]`);
      if (virtualBtn) {
        virtualBtn.click();
      }
      e.preventDefault();
    }
  });
})();
