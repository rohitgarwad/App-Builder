// script.js
// Module 1 – Core Calculation (Calculator class)
// The Calculator class is pure and does not interact with the DOM.

class Calculator {
  constructor() {
    this.expression = '';
  }

  // Validate and append a character to the expression.
  // Allowed characters: digits, decimal point, operators (+ - * / × ÷)
  append(char) {
    const validChars = /[0-9.+\-*/×÷]/;
    if (!validChars.test(char)) {
      throw new Error('Invalid character');
    }
    // Prevent multiple consecutive operators (except minus for negative numbers)
    const lastChar = this.expression.slice(-1);
    const operators = '+-*/×÷';
    if (operators.includes(lastChar) && operators.includes(char) && !(char === '-' && lastChar !== '-')) {
      // Replace the previous operator with the new one
      this.expression = this.expression.slice(0, -1) + char;
    } else {
      this.expression += char;
    }
  }

  clear() {
    this.expression = '';
  }

  backspace() {
    this.expression = this.expression.slice(0, -1);
  }

  // Evaluate the current expression safely.
  evaluate() {
    if (!this.expression) {
      throw new Error('Invalid expression');
    }
    // Replace UI specific symbols with JavaScript operators.
    let sanitized = this.expression.replace(/×/g, '*').replace(/÷/g, '/');
    // Prevent malicious code – allow only numbers, operators, decimal point and parentheses.
    if (!/^[0-9+\-*/.()\s]+$/.test(sanitized)) {
      throw new Error('Invalid expression');
    }
    let result;
    try {
      // Using Function constructor for evaluation.
      // The expression is wrapped in parentheses to avoid issues with leading operators.
      result = Function('return (' + sanitized + ')')();
    } catch (e) {
      // Re‑throw syntax errors as a generic invalid expression error.
      if (e instanceof SyntaxError) {
        throw new Error('Invalid expression');
      }
      throw e;
    }
    // Detect division by zero (result is Infinity or -Infinity).
    if (result === Infinity || result === -Infinity) {
      throw new Error('Division by zero');
    }
    // NaN also indicates an invalid calculation.
    if (Number.isNaN(result)) {
      throw new Error('Invalid expression');
    }
    // Store the result as the new expression (as a string) for further calculations.
    this.expression = String(result);
    return result;
  }
}

// Module 2 – UI Controller (UIController object)
const UIController = {
  init(calculatorInstance) {
    this.calculator = calculatorInstance;
    this.displayEl = document.getElementById('display');
    this.buttonsContainer = document.querySelector('.buttons-grid');

    // Bind event listeners.
    this.buttonsContainer.addEventListener('click', (e) => this.handleButtonClick(e));
    document.addEventListener('keydown', (e) => this.handleKeyPress(e));

    // Initial display.
    this.updateDisplay();
  },

  handleButtonClick(event) {
    event.preventDefault();
    const button = event.target.closest('button[data-value]');
    if (!button) return;
    const value = button.dataset.value;
    this.processInput(value);
  },

  handleKeyPress(event) {
    const key = event.key;
    // Map the key to the corresponding button value.
    const keyMap = {
      'Enter': '=',
      '=': '=',
      'Backspace': '←',
      'Escape': 'C',
      '/': '/',
      '*': '*',
      'x': '*',
      'X': '*',
      '-': '-',
      '+': '+',
      '.': '.',
      ',': '.',
    };
    // Digits 0‑9 are passed through directly.
    if (/^[0-9]$/.test(key)) {
      this.processInput(key);
      return;
    }
    if (keyMap[key] !== undefined) {
      this.processInput(keyMap[key]);
      event.preventDefault();
    }
  },

  processInput(value) {
    try {
      switch (value) {
        case 'C':
          this.clearDisplay();
          break;
        case '←':
          this.backspace();
          break;
        case '=':
          this.evaluate();
          break;
        default:
          // Append numbers, decimal point, or operators.
          this.calculator.append(value);
          this.updateDisplay();
      }
    } catch (err) {
      this.showError(err.message);
    }
  },

  evaluate() {
    try {
      const result = this.calculator.evaluate();
      this.updateDisplay(); // expression now holds the result.
    } catch (err) {
      this.showError(err.message);
    }
  },

  updateDisplay() {
    this.displayEl.textContent = this.calculator.expression || '0';
  },

  showError(message) {
    const original = this.displayEl.textContent;
    this.displayEl.textContent = message;
    this.displayEl.classList.add('error');
    setTimeout(() => {
      this.displayEl.classList.remove('error');
      this.displayEl.textContent = original;
    }, 1500);
  },

  clearDisplay() {
    this.calculator.clear();
    this.updateDisplay();
  },

  backspace() {
    this.calculator.backspace();
    this.updateDisplay();
  },
};

// Module 3 – Application Bootstrap
document.addEventListener('DOMContentLoaded', () => {
  const calc = new Calculator();
  UIController.init(calc);
});
