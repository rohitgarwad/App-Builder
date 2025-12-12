# Responsive Calculator

A modern, responsive web-based calculator that works seamlessly across desktop, tablet, and mobile devices. It supports basic arithmetic operations, keyboard shortcuts, and provides clear error handling for invalid inputs.

## Features
- Basic arithmetic operations: addition, subtraction, multiplication, division
- Real-time expression evaluation
- Keyboard support for numbers, operators, Enter (equals), and Escape (clear)
- Responsive layout that adapts to desktop, tablet, and mobile screens
- Clear error messages for division by zero and malformed expressions
- Simple, clean UI with a dark theme

## Tech Stack
- HTML5
- CSS3 (Flexbox & Grid for layout)
- Vanilla JavaScript (ES6+)

## Installation / Setup
1. Clone the repository:
   '''bash
   git clone <repository-url>
   '''
2. Navigate to the project directory:
   '''bash
   cd responsive-calculator
   '''
3. Open `index.html` in your preferred web browser. No additional build steps or dependencies are required.

## Usage
- **Mouse**: Click the calculator buttons to input numbers and operations. Press the `=` button to evaluate the expression.
- **Keyboard shortcuts**:
  - Numbers `0-9` and `.` for decimal points
  - `+`, `-`, `*`, `/` for operations
  - `Enter` to calculate (same as `=` button)
  - `Escape` to clear the current input (same as `C` button)
- The result or any error message will be displayed in the screen area at the top.

## Responsive Design
The calculator layout adjusts automatically:

- **Desktop**:
  ![Desktop screenshot](./screenshots/desktop.png)
- **Tablet**:
  ![Tablet screenshot](./screenshots/tablet.png)
- **Mobile**:
  ![Mobile screenshot](./screenshots/mobile.png)

*(Replace the placeholder images with actual screenshots of the application on each device type.)*

## Error Handling
- **Division by zero**: Attempting to divide by zero will display `Error` in the display area.
- **Invalid input**: Any malformed expression (e.g., `5++2`) will also result in `Error`.
- The UI highlights the error by showing the text "Error" in the display area, allowing the user to clear and try again.

## Contributing
Contributions are welcome! Feel free to open issues or submit pull requests for improvements, bug fixes, or new features.

## License
This project is licensed under the **MIT License**. See the `LICENSE` file for details.
