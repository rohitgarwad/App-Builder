# Web Calculator Documentation

## Project Overview

This project implements a simple web-based calculator using plain **HTML**, **CSS**, and **JavaScript**. It provides a clean, responsive user interface that works across desktop and mobile browsers, allowing users to perform basic arithmetic operations.

## Features

- Basic arithmetic: addition, subtraction, multiplication, division.
- Support for decimal numbers and negative values.
- Clear (C) and backspace (⌫) functionality.
- Keyboard input: numbers, operators, `Enter` for equals, `Esc` to clear, and `Backspace` to delete.
- Real‑time display of the current expression and result.
- Error handling for invalid operations (e.g., division by zero) with user‑friendly messages.
- Responsive layout that adapts to various screen sizes, including mobile devices.

## Tech Stack

- **HTML** – Structure of the calculator UI.
- **CSS** – Styling and responsive design.
- **JavaScript** – Core calculator logic, event handling, and DOM manipulation.

## Setup

1. Clone or download the repository.
2. Ensure the following files are present:
   - `index.html`
   - `styles.css`
   - `script.js`
3. Open `index.html` in any modern web browser (Chrome, Firefox, Edge, Safari, etc.). No server or build step is required.

## Usage

- **Button Controls**: Click the on‑screen buttons to input numbers and operators. The `=` button computes the result, `C` clears the entire expression, and `⌫` deletes the last character.
- **Keyboard Controls**:
  - Numbers (`0‑9`) and decimal point (`.`) input the corresponding characters.
  - Operators (`+`, `-`, `*`, `/`) add the respective operation to the expression.
  - `Enter` or `=` computes the result.
  - `Esc` clears the calculator (same as the `C` button).
  - `Backspace` removes the last character (same as the `⌫` button).
- **Error Handling**: If an invalid expression is entered (e.g., division by zero or malformed syntax), the display shows `Error` and the calculator resets the next input.

## Responsive Design

The calculator layout uses flexible CSS grid and media queries to ensure usability on various devices. On smaller screens (mobile phones and tablets), buttons resize and stack appropriately, providing a touch‑friendly interface.
