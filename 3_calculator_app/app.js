// app.js - Core calculator logic
// -------------------------------------------------
// This script implements the calculator functionality described in the task.
// It assumes the existence of the HTML structure from index.html and the
// CSS classes defined in style.css.

// -------------------------------------------------
// DOM References
const display = document.getElementById('display');
const buttons = document.querySelectorAll('.buttons button');

// -------------------------------------------------
// State Management
const calculatorState = {
    currentInput: '0',   // what is shown on the display (as string)
    previousValue: null, // numeric value stored before an operator
    operator: null,      // '+', '-', '*', '/' or null
    resetNext: false     // flag indicating the next digit should start a new input
};

// -------------------------------------------------
// Utility Functions
/**
 * Update the visual display to reflect the current input.
 */
function updateDisplay() {
    display.textContent = calculatorState.currentInput;
    if (calculatorState.currentInput === 'Error') {
        display.classList.add('error');
    } else {
        display.classList.remove('error');
    }
}

/** Clear only the current entry (CE) */
function clearEntry() {
    calculatorState.currentInput = '0';
    calculatorState.resetNext = false;
    updateDisplay();
}

/** Reset the entire calculator (AC) */
function allClear() {
    calculatorState.currentInput = '0';
    calculatorState.previousValue = null;
    calculatorState.operator = null;
    calculatorState.resetNext = false;
    updateDisplay();
}

/**
 * Perform a basic arithmetic operation.
 * @param {number} a
 * @param {number} b
 * @param {string} operator One of '+', '-', '*', '/'
 * @returns {number}
 * @throws {Error} on division by zero
 */
function performOperation(a, b, operator) {
    switch (operator) {
        case '+':
            return a + b;
        case '-':
            return a - b;
        case '*':
            return a * b;
        case '/':
            if (b === 0) {
                throw new Error('Division by zero');
            }
            return a / b;
        default:
            return b; // should not happen, but safe fallback
    }
}

// -------------------------------------------------
// Event Handlers
/** Handle digit (0‑9) and decimal point input */
function handleDigit(digit) {
    if (calculatorState.resetNext) {
        // start a new number after an operator or equals
        calculatorState.currentInput = digit === '.' ? '0.' : digit;
        calculatorState.resetNext = false;
        updateDisplay();
        return;
    }

    // Prevent multiple leading zeros (except when decimal point follows)
    if (calculatorState.currentInput === '0' && digit !== '.') {
        calculatorState.currentInput = digit;
        updateDisplay();
        return;
    }

    // Prevent multiple decimal points
    if (digit === '.' && calculatorState.currentInput.includes('.')) {
        return; // ignore extra decimal
    }

    calculatorState.currentInput += digit;
    updateDisplay();
}

/** Handle operator buttons (+, -, *, /) */
function handleOperator(op) {
    try {
        const inputValue = parseFloat(calculatorState.currentInput);
        if (calculatorState.operator && calculatorState.previousValue !== null && !calculatorState.resetNext) {
            // Compute pending operation first
            const result = performOperation(calculatorState.previousValue, inputValue, calculatorState.operator);
            calculatorState.previousValue = result;
            calculatorState.currentInput = String(result);
        } else {
            calculatorState.previousValue = inputValue;
        }
        calculatorState.operator = op;
        calculatorState.resetNext = true;
        updateDisplay();
    } catch (e) {
        calculatorState.currentInput = 'Error';
        updateDisplay();
    }
}

/** Handle the equals (=) button */
function handleEquals() {
    if (!calculatorState.operator || calculatorState.previousValue === null) {
        return; // nothing to compute
    }
    try {
        const inputValue = parseFloat(calculatorState.currentInput);
        const result = performOperation(calculatorState.previousValue, inputValue, calculatorState.operator);
        calculatorState.currentInput = String(result);
        calculatorState.previousValue = null;
        calculatorState.operator = null;
        calculatorState.resetNext = true;
        updateDisplay();
    } catch (e) {
        calculatorState.currentInput = 'Error';
        updateDisplay();
    }
}

/** Handle clear actions (CE or AC) */
function handleClear(type) {
    if (type === 'CE') {
        clearEntry();
    } else if (type === 'AC') {
        allClear();
    }
}

// -------------------------------------------------
// Button Click Binding
buttons.forEach(button => {
    const action = button.dataset.action;
    if (!action) return; // safety

    button.addEventListener('click', () => {
        switch (action) {
            case 'digit':
                handleDigit(button.dataset.value);
                break;
            case 'decimal':
                handleDigit('.');
                break;
            case 'add':
                handleOperator('+');
                break;
            case 'subtract':
                handleOperator('-');
                break;
            case 'multiply':
                handleOperator('*');
                break;
            case 'divide':
                handleOperator('/');
                break;
            case 'equals':
                handleEquals();
                break;
            case 'clearEntry':
                handleClear('CE');
                break;
            case 'allClear':
                handleClear('AC');
                break;
            default:
                // no‑op for unknown actions
                break;
        }
    });
});

// -------------------------------------------------
// Keyboard Support
document.addEventListener('keydown', e => {
    const key = e.key;
    // Digits and decimal point
    if (/^[0-9]$/.test(key)) {
        handleDigit(key);
        return;
    }
    if (key === '.' || key === ',') {
        handleDigit('.');
        return;
    }
    // Operators
    if (key === '+' ) { handleOperator('+'); return; }
    if (key === '-' ) { handleOperator('-'); return; }
    if (key === '*' ) { handleOperator('*'); return; }
    if (key === '/' ) { handleOperator('/'); return; }
    // Enter / =
    if (key === 'Enter' || key === '=') { handleEquals(); return; }
    // Backspace -> clear entry (CE)
    if (key === 'Backspace') { handleClear('CE'); return; }
    // Escape -> all clear (AC)
    if (key === 'Escape') { handleClear('AC'); return; }
});

// -------------------------------------------------
// Initialize display on page load
updateDisplay();

// Optional export for testing environments (e.g., Node with jsdom)
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        calculatorState,
        updateDisplay,
        clearEntry,
        allClear,
        performOperation,
        handleDigit,
        handleOperator,
        handleEquals,
        handleClear,
    };
}
