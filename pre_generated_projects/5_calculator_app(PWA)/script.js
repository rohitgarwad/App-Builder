// script.js

class Calculator {
  constructor() {
    this.currentValue = "";
    this.previousValue = "";
    this.operator = null;
    this.display = document.getElementById("display");
    this.historyListEl = document.getElementById("history-list");
    this.history = [];
    this.maxHistory = 20;
    this.loadHistoryFromStorage();
  }

  inputDigit(digit) {
    if (digit === "0" && this.currentValue === "0") return;
    this.currentValue += digit;
    this.updateDisplay();
    this.vibrateShort();
  }

  inputDecimal() {
    if (!this.currentValue.includes(".")) {
      this.currentValue = this.currentValue || "0";
      this.currentValue += ".";
      this.updateDisplay();
      this.vibrateShort();
    }
  }

  setOperator(op) {
    if (this.currentValue === "" && this.previousValue === "") return;

    if (this.currentValue !== "" && this.previousValue !== "" && this.operator) {
      this.calculate(true); // chained operations
    }

    if (this.currentValue !== "") {
      this.previousValue = this.currentValue;
      this.currentValue = "";
    }

    this.operator = op;
    this.vibrateShort();
  }

  calculate(isChained = false) {
    if (!this.operator || this.currentValue === "" || this.previousValue === "") return;

    const prev = parseFloat(this.previousValue);
    const curr = parseFloat(this.currentValue);
    let result;

    switch (this.operator) {
      case "add": result = prev + curr; break;
      case "subtract": result = prev - curr; break;
      case "multiply": result = prev * curr; break;
      case "divide":
        if (curr === 0) {
          this.currentValue = "Error";
          this.previousValue = "";
          this.operator = null;
          this.updateDisplay();
          this.addToHistory(`${prev} ÷ 0`, "Error");
          this.vibrateError();
          return;
        }
        result = prev / curr;
        break;
      default:
        return;
    }

    const expression = `${prev} ${this.operatorSymbol(this.operator)} ${curr}`;
    this.currentValue = String(result);
    this.addToHistory(expression, this.currentValue);
    this.previousValue = isChained ? this.currentValue : "";
    this.operator = isChained ? this.operator : null;
    this.updateDisplay();
    this.vibrateMedium();
  }

  operatorSymbol(op) {
    switch (op) {
      case "add": return "+";
      case "subtract": return "-";
      case "multiply": return "×";
      case "divide": return "÷";
      default: return "";
    }
  }

  clearEntry() {
    this.currentValue = "";
    this.updateDisplay();
    this.vibrateShort();
  }

  allClear() {
    this.currentValue = "";
    this.previousValue = "";
    this.operator = null;
    this.updateDisplay();
    this.vibrateShort();
  }

  updateDisplay() {
    this.display.textContent = this.currentValue || "0";
  }

  // History management
  addToHistory(expression, result) {
    const entry = `${expression} = ${result}`;
    this.history.unshift(entry);
    if (this.history.length > this.maxHistory) {
      this.history.pop();
    }
    this.saveHistoryToStorage();
    this.renderHistory();
  }

  renderHistory() {
    this.historyListEl.innerHTML = "";
    this.history.forEach(item => {
      const li = document.createElement("li");
      li.textContent = item;
      this.historyListEl.appendChild(li);
    });
  }

  clearHistory() {
    this.history = [];
    this.saveHistoryToStorage();
    this.renderHistory();
    this.vibrateShort();
  }

  saveHistoryToStorage() {
    try {
      localStorage.setItem("calculator_history", JSON.stringify(this.history));
    } catch (e) {
      console.warn("Failed to save history", e);
    }
  }

  loadHistoryFromStorage() {
    try {
      const stored = localStorage.getItem("calculator_history");
      if (stored) {
        this.history = JSON.parse(stored);
        this.renderHistory();
      }
    } catch (e) {
      console.warn("Failed to load history", e);
    }
  }

  // Vibration helpers
  vibrateShort() {
    if (navigator.vibrate) {
      navigator.vibrate(10);
    }
  }

  vibrateMedium() {
    if (navigator.vibrate) {
      navigator.vibrate(30);
    }
  }

  vibrateError() {
    if (navigator.vibrate) {
      navigator.vibrate([30, 40, 30]);
    }
  }
}

const calc = new Calculator();

function handleButtonClick(event) {
  const btn = event.target.closest(".btn");
  if (!btn) return;

  const action = btn.dataset.action;
  const value = btn.textContent;

  switch (action) {
    case "digit": calc.inputDigit(value); break;
    case "decimal": calc.inputDecimal(); break;
    case "add": calc.setOperator("add"); break;
    case "subtract": calc.setOperator("subtract"); break;
    case "multiply": calc.setOperator("multiply"); break;
    case "divide": calc.setOperator("divide"); break;
    case "equals": calc.calculate(); break;
    case "clearEntry": calc.clearEntry(); break;
    case "allClear": calc.allClear(); break;
  }
}

document.querySelectorAll(".btn").forEach(btn =>
  btn.addEventListener("click", handleButtonClick)
);

function handleKeyPress(event) {
  const key = event.key;

  if (key >= "0" && key <= "9") {
    calc.inputDigit(key);
  } else if (key === ".") {
    calc.inputDecimal();
  } else if (key === "+") {
    calc.setOperator("add");
  } else if (key === "-") {
    calc.setOperator("subtract");
  } else if (key === "*") {
    calc.setOperator("multiply");
  } else if (key === "/") {
    calc.setOperator("divide");
  } else if (key === "Enter" || key === "=") {
    event.preventDefault();
    calc.calculate();
  } else if (key === "Backspace") {
    calc.clearEntry();
  } else if (key === "Escape") {
    calc.allClear();
  }
}

document.addEventListener("keydown", handleKeyPress);

// Theme toggle
const themeToggleBtn = document.getElementById("theme-toggle");
const rootHtml = document.documentElement;

function loadTheme() {
  const savedTheme = localStorage.getItem("calculator_theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    rootHtml.setAttribute("data-theme", savedTheme);
  }
  updateThemeToggleLabel();
}

function saveTheme(theme) {
  localStorage.setItem("calculator_theme", theme);
}

function updateThemeToggleLabel() {
  const current = rootHtml.getAttribute("data-theme") || "dark";
  themeToggleBtn.textContent = current === "dark" ? "Light mode" : "Dark mode";
}

themeToggleBtn.addEventListener("click", () => {
  const current = rootHtml.getAttribute("data-theme") || "dark";
  const nextTheme = current === "dark" ? "light" : "dark";
  rootHtml.setAttribute("data-theme", nextTheme);
  saveTheme(nextTheme);
  updateThemeToggleLabel();
});

loadTheme();

// Clear history button
const clearHistoryBtn = document.getElementById("clear-history");
clearHistoryBtn.addEventListener("click", () => calc.clearHistory());

// Export for testing if needed
// export default calc;