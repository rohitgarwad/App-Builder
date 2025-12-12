# ColourfulTodo

## 1. Project Overview

**ColourfulTodo** is a lightweight, vanilla-JavaScript to-do list application that brings a splash of color to task management. It lets users create, edit, delete, and complete tasks, filter them by status, and reorder tasks via drag-and-drop. All data is persisted locally using **localStorage**, so your tasks stay intact across page reloads without any backend.

## 2. Demo

> *[Demo GIF / Screenshot placeholder]*

> **Live Demo:** https://your-live-demo-url.example.com (replace with actual URL)

## 3. Tech Stack

- **HTML5** – markup for the application layout.
- **CSS3** – styling with a vibrant colour palette and responsive design.
- **JavaScript (ES6+)** – core functionality, DOM manipulation, and localStorage handling.
- **No external frameworks or libraries** – pure vanilla implementation.

## 4. Installation / Setup

'''bash
# Clone the repository
git clone https://github.com/yourusername/colourfultodo.git
cd colourfultodo

# Open the app in a browser (no build step required)
# You can double-click `index.html` or serve it via a simple HTTP server
# Example using Python's built-in server:
python -m http.server 8000
# Then navigate to http://localhost:8000 in your browser
'''

## 5. Usage Guide

1. **Add a task** – Type a task description into the input field at the top and press **Enter** or click the **Add** button.
2. **Edit a task** – Click the pencil icon on a task, modify the text, and press **Enter** to save.
3. **Delete a task** – Click the trash-can icon to remove a task permanently.
4. **Mark as complete** – Click the checkbox next to a task; completed tasks are styled with a strikethrough.
5. **Filter tasks** – Use the filter buttons (All / Active / Completed) to view tasks by status.
6. **Drag-and-drop** – Click and hold a task, then drag it to a new position in the list. The order is saved automatically.

All actions are saved to **localStorage**, so your list persists across sessions.

## 6. Design Decisions

- **Colour Palette** – Bright, contrasting colors are used to differentiate task states and UI controls, enhancing visual feedback.
- **LocalStorage Persistence** – Chosen for simplicity; it eliminates the need for a backend while providing a seamless user experience.
- **Responsive Design** – The layout adapts to mobile, tablet, and desktop widths using flexible CSS grid/flexbox techniques.
- **Accessibility** – Semantic HTML elements and ARIA attributes are employed where appropriate to improve keyboard navigation and screen-reader support.

## 7. Folder Structure

'''
├── index.html          # Main HTML file – entry point of the app
├── styles.css          # Global CSS styling and colour definitions
├── script.js           # JavaScript logic: task CRUD, drag-and-drop, storage
└── README.md           # Project documentation (this file)
'''

## 8. Contributing

Contributions are welcome! To get started:

1. Fork the repository.
2. Create a new branch for your feature or bug-fix:
   '''bash
   git checkout -b feature/your-feature-name
   '''
3. Make your changes, ensuring code style consistency with the existing files.
4. Test the application locally.
5. Submit a pull request with a clear description of the changes.

Please follow the existing coding conventions and include relevant documentation updates.

## 9. License

This project is licensed under the **MIT License** – see the `LICENSE` file for details.
