// Core constants and utility functions for Colorful Todo App
// This script runs in the browser; no module imports.

// DOM references
const taskListEl = document.getElementById('task-list');
const newTaskForm = document.getElementById('new-task-form');
const newTaskInput = document.getElementById('new-task-input');
const filterButtons = document.querySelectorAll('.filter-btn');

// Global state
let tasks = [];
let currentFilter = 'all';
let draggedId = null; // ID of the task being dragged

/**
 * Retrieve tasks from localStorage.
 * @returns {Array} Array of task objects (or empty array if none).
 */
function getTasksFromStorage() {
  const data = localStorage.getItem('colorfulTodoTasks');
  return data ? JSON.parse(data) : [];
}

/**
 * Persist current tasks array to localStorage.
 */
function saveTasksToStorage() {
  localStorage.setItem('colorfulTodoTasks', JSON.stringify(tasks));
}

/**
 * Task object shape documentation:
 * {
 *   id: string,        // unique identifier (generated via Date.now())
 *   text: string,      // trimmed task description
 *   completed: boolean,// completion status, default false
 *   order: number      // position index based on insertion order
 * }
 */
function createTask(text) {
  // Ensure the global tasks array is used for ordering.
  const order = tasks.length;
  return {
    id: Date.now().toString(),
    text: text.trim(),
    completed: false,
    order: order,
  };
}

/**
 * Load tasks from storage, sort them, and render.
 */
function loadTasks() {
  tasks = getTasksFromStorage();
  tasks.sort((a, b) => a.order - b.order);
  // renderTasks will be defined later; call if exists.
  if (typeof renderTasks === 'function') {
    renderTasks();
  }
}

/**
 * Escape HTML special characters to prevent XSS when inserting task text.
 * @param {string} unsafe - The raw string.
 * @returns {string} - Escaped string safe for innerHTML.
 */
function escapeHtml(unsafe) {
  return unsafe
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

/**
 * Render the task list based on the provided filter.
 * @param {string} [filter=currentFilter] - One of 'all', 'active', 'completed'.
 */
function renderTasks(filter = currentFilter) {
  // Clear existing list
  taskListEl.innerHTML = '';

  // Determine which tasks to display
  const filteredTasks = tasks.filter(task => {
    if (filter === 'all') return true;
    if (filter === 'active') return !task.completed;
    if (filter === 'completed') return task.completed;
    // Fallback to all if unknown filter
    return true;
  });

  // Build DOM elements for each task
  filteredTasks.forEach(task => {
    const li = document.createElement('li');
    li.className = 'task-item' + (task.completed ? ' completed' : '');
    li.setAttribute('draggable', 'true');
    li.dataset.id = task.id;

    // Construct inner HTML
    li.innerHTML = `
      <span class="drag-handle" aria-label="drag">&#x2261;</span>
      <input type="checkbox" class="complete-toggle" ${task.completed ? 'checked' : ''}>
      <span class="task-text">${escapeHtml(task.text)}</span>
      <div class="task-actions">
        <button class="edit-btn" aria-label="edit">&#x270E;</button>
        <button class="delete-btn" aria-label="delete">&#x2716;</button>
      </div>
    `;

    taskListEl.appendChild(li);
  });

  // Bind per-item event listeners (implementation added later)
  if (typeof attachTaskEventListeners === 'function') {
    attachTaskEventListeners();
  }
}

/**
 * Reassign sequential order values to all tasks.
 * This should be called after deletions or reorder operations to keep the
 * `order` property contiguous (0,1,2,...).
 */
function reassignOrder() {
  tasks.forEach((t, i) => {
    t.order = i;
  });
}

/**
 * Add a new task based on the provided text.
 * @param {string} text - Raw task description entered by the user.
 */
function addTask(text) {
  const task = createTask(text);
  tasks.push(task);
  saveTasksToStorage();
  renderTasks();
}

/**
 * Edit an existing task's text.
 * @param {string} id - The unique identifier of the task to edit.
 * @param {string} newText - The new task description.
 */
function editTask(id, newText) {
  const task = tasks.find(t => t.id === id);
  if (task) {
    task.text = newText.trim();
    saveTasksToStorage();
    renderTasks();
  }
}

/**
 * Delete a task by its id and reassign order values.
 * @param {string} id - The unique identifier of the task to delete.
 */
function deleteTask(id) {
  tasks = tasks.filter(t => t.id !== id);
  reassignOrder();
  saveTasksToStorage();
  renderTasks();
}

/**
 * Toggle the completion status of a task.
 * @param {string} id - The unique identifier of the task.
 */
function toggleComplete(id) {
  const task = tasks.find(t => t.id === id);
  if (task) {
    task.completed = !task.completed;
    saveTasksToStorage();
    renderTasks();
  }
}

/**
 * Update the UI to reflect the currently active filter button.
 */
function updateActiveFilterUI() {
  filterButtons.forEach(btn => {
    if (btn.dataset.filter === currentFilter) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
}

/**
 * Attach listeners that are global to the app (form submission, filter buttons).
 */
function attachGlobalEventListeners() {
  // Handle new task submission
  newTaskForm.addEventListener('submit', e => {
    e.preventDefault();
    const value = newTaskInput.value.trim();
    if (value) {
      addTask(value);
      newTaskInput.value = '';
    }
  });

  // Handle filter button clicks
  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      currentFilter = btn.dataset.filter;
      updateActiveFilterUI();
      renderTasks();
    });
  });

  // Initialise active filter UI on load
  updateActiveFilterUI();
}

/**
 * Attach per-task event listeners after the task list is rendered.
 */
function attachTaskEventListeners() {
  const taskItems = document.querySelectorAll('.task-item');
  taskItems.forEach(li => {
    const id = li.dataset.id;
    const deleteBtn = li.querySelector('.delete-btn');
    const editBtn = li.querySelector('.edit-btn');
    const completeToggle = li.querySelector('.complete-toggle');

    if (deleteBtn) {
      deleteBtn.addEventListener('click', () => deleteTask(id));
    }
    if (editBtn) {
      editBtn.addEventListener('click', () => {
        const currentText = li.querySelector('.task-text').textContent;
        const newText = prompt('Edit task:', currentText);
        if (newText !== null) {
          editTask(id, newText);
        }
      });
    }
    if (completeToggle) {
      completeToggle.addEventListener('change', () => toggleComplete(id));
    }

    // Drag-and-drop event listeners for reordering
    li.addEventListener('dragstart', e => {
      draggedId = li.dataset.id;
      e.dataTransfer.effectAllowed = 'move';
      li.classList.add('dragging');
    });

    li.addEventListener('dragover', e => {
      e.preventDefault(); // Necessary to allow a drop
      e.dataTransfer.dropEffect = 'move';
    });

    li.addEventListener('drop', e => {
      e.preventDefault();
      const targetId = li.dataset.id;
      if (draggedId && draggedId !== targetId) {
        const fromIndex = tasks.findIndex(t => t.id === draggedId);
        const toIndex = tasks.findIndex(t => t.id === targetId);
        if (fromIndex > -1 && toIndex > -1) {
          const [moved] = tasks.splice(fromIndex, 1);
          // Adjust insertion index when moving forward
          const insertAt = fromIndex < toIndex ? toIndex - 1 : toIndex;
          tasks.splice(insertAt, 0, moved);
          reassignOrder();
          saveTasksToStorage();
          renderTasks();
        }
      }
    });

    li.addEventListener('dragend', () => {
      li.classList.remove('dragging');
      draggedId = null;
    });
  });
}

// Expose utilities on the global window object for debugging / external access.
window.taskListEl = taskListEl;
window.newTaskForm = newTaskForm;
window.newTaskInput = newTaskInput;
window.filterButtons = filterButtons;
window.tasks = tasks;
window.currentFilter = currentFilter;
window.getTasksFromStorage = getTasksFromStorage;
window.saveTasksToStorage = saveTasksToStorage;
window.createTask = createTask;
window.loadTasks = loadTasks;
window.renderTasks = renderTasks;
window.escapeHtml = escapeHtml;
window.reassignOrder = reassignOrder;
window.addTask = addTask;
window.editTask = editTask;
window.deleteTask = deleteTask;
window.toggleComplete = toggleComplete;
window.updateActiveFilterUI = updateActiveFilterUI;
window.attachGlobalEventListeners = attachGlobalEventListeners;
window.attachTaskEventListeners = attachTaskEventListeners;

// Initialize the app once the DOM is fully loaded.
document.addEventListener('DOMContentLoaded', () => {
  attachGlobalEventListeners();
  loadTasks();
});
