// Calculator class encapsulating calculation logic
// This file is intended to be used in a browser environment.
// The class is attached to the global window object for easy access.

class Calculator {
    constructor() {
        // The current number being entered as a string (e.g., "12.3")
        this.currentInput = '';
        // The stored previous value (as a number) when an operator is set
        this.previousValue = null;
        // The current operator (+, -, *, /) or null if none
        this.operator = null;
    }

    /**
     * Append a digit or decimal point to the current input.
     * Prevents multiple decimal points in a single number.
     * Also guards against invalid sequences like multiple leading zeros.
     * @param {string} value - A single character representing the digit or '.'
     */
    append(value) {
        // Guard against multiple decimal points
        if (value === '.' && this.currentInput.includes('.')) {
            // Ignore additional decimal points
            return;
        }
        // Guard against multiple leading zeros (e.g., "00")
        if (value >= '0' && value <= '9') {
            if (this.currentInput === '0' && value === '0') {
                // Ignore additional leading zero
                return;
            }
            if (this.currentInput === '0' && value !== '0' && value !== '.') {
                // Replace leading zero with the new digit
                this.currentInput = value;
                return;
            }
        }
        this.currentInput += value;
    }

    /**
     * Set the operator for the next calculation.
     * Stores the current input as previousValue and clears the input buffer.
     * @param {string} op - One of '+', '-', '*', '/'
     */
    setOperator(op) {
        // If there is a current input, move it to previousValue
        if (this.currentInput !== '') {
            this.previousValue = parseFloat(this.currentInput);
        }
        // If there is already a previousValue and an operator, we could chain calculations,
        // but for simplicity we just store the new operator.
        this.operator = op;
        this.currentInput = '';
    }

    /**
     * Perform the calculation using previousValue, operator, and currentInput.
     * Handles division by zero by returning the string 'Error'.
     * After calculation, the result becomes the new previousValue.
     * @returns {string} - The result as a string (or 'Error')
     */
    calculate() {
        if (this.operator === null || this.currentInput === '' || this.previousValue === null) {
            // Nothing to calculate – just return what should be displayed
            return this.getDisplay();
        }

        const current = parseFloat(this.currentInput);
        let result;
        switch (this.operator) {
            case '+':
                result = this.previousValue + current;
                break;
            case '-':
                result = this.previousValue - current;
                break;
            case '*':
                result = this.previousValue * current;
                break;
            case '/':
                if (current === 0) {
                    // Division by zero – reset state and indicate error
                    this.clear();
                    return 'Error';
                }
                result = this.previousValue / current;
                break;
            default:
                // Unknown operator – treat as no‑op
                result = current;
        }
        // Store result for potential further operations
        this.previousValue = result;
        this.currentInput = '';
        this.operator = null;
        // Return result as a string for display purposes
        return result.toString();
    }

    /**
     * Reset the calculator to its initial state.
     */
    clear() {
        this.currentInput = '';
        this.previousValue = null;
        this.operator = null;
    }

    /**
     * Remove the last character from the current input.
     */
    backspace() {
        this.currentInput = this.currentInput.slice(0, -1);
    }

    /**
     * Get the string that should be shown on the calculator display.
     * Preference: current input > previous value > '0'
     * @returns {string}
     */
    getDisplay() {
        if (this.currentInput !== '') {
            return this.currentInput;
        }
        if (this.previousValue !== null) {
            // Remove trailing .0 for integer results for a cleaner UI
            const str = this.previousValue.toString();
            return str;
        }
        return '0';
    }
}

// Expose the Calculator class globally for use in other scripts or inline handlers.
if (typeof window !== 'undefined') {
    window.Calculator = Calculator;
}

// ---------------------------------------------------------------------------
// Instantiate calculator
// ---------------------------------------------------------------------------
const calc = new Calculator();

// ---------------------------------------------------------------------------
// DOM interaction and event wiring
// ---------------------------------------------------------------------------

// Ensure the DOM is fully loaded before querying elements and attaching listeners.
document.addEventListener('DOMContentLoaded', () => {
    // Grab the display element and all calculator buttons
    const display = document.getElementById('display');
    const buttons = document.querySelectorAll('.btn');

    // Helper to refresh the display after any operation
    const updateDisplay = () => {
        if (display) {
            display.value = calc.getDisplay();
        }
    };

    // Helper to perform calculation with UI error handling
    // Returns true if an error was shown and a reset scheduled.
    const performCalculation = () => {
        try {
            const result = calc.calculate();
            if (result === 'Error') {
                if (display) display.value = 'Error';
                setTimeout(() => {
                    calc.clear();
                    updateDisplay();
                }, 1500);
                return true; // error handled
            }
        } catch (e) {
            if (display) display.value = 'Error';
            setTimeout(() => {
                calc.clear();
                updateDisplay();
            }, 1500);
            return true;
        }
        return false; // no error
    };

    // Attach click listeners to each button
    buttons.forEach(button => {
        button.addEventListener('click', () => {
            const key = button.dataset.key;
            if (!key) {
                return; // No action if data-key is missing
            }
            let errorOccurred = false;
            // Dispatch based on the key value
            if (key === 'C') {
                calc.clear();
            } else if (key === '←' || key === 'backspace') {
                calc.backspace();
            } else if (key === '=') {
                errorOccurred = performCalculation();
            } else if (['+', '-', '*', '/'].includes(key)) {
                calc.setOperator(key);
            } else {
                // Assume any other key is a digit or decimal point
                calc.append(key);
            }
            // Update the visual display after handling the key, unless an error UI is active
            if (!errorOccurred) {
                updateDisplay();
            }
        });
    });

    // Keyboard handling
    document.addEventListener('keydown', (e) => {
        const key = e.key;
        let handled = false;
        let errorOccurred = false;
        if (key >= '0' && key <= '9') {
            calc.append(key);
            handled = true;
        } else if (key === '.') {
            calc.append('.');
            handled = true;
        } else if (['+', '-', '*', '/'].includes(key)) {
            calc.setOperator(key);
            handled = true;
        } else if (key === 'Enter' || key === '=') {
            errorOccurred = performCalculation();
            handled = true;
        } else if (key === 'Backspace') {
            calc.backspace();
            handled = true;
        } else if (key === 'Escape') {
            calc.clear();
            handled = true;
        }
        if (handled) {
            e.preventDefault();
            if (!errorOccurred) {
                updateDisplay();
            }
        }
    });

    // Initial display state
    updateDisplay();
});
