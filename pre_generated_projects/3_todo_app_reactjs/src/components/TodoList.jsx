import React, { useState } from 'react';

const TodoList = () => {
  const [tasks, setTasks] = useState([]);
  const [newTask, setNewTask] = useState('');
  const [editing, setEditing] = useState(null);
  const [editedTask, setEditedTask] = useState('');

  const addTask = () => {
    if (newTask !== '') {
      setTasks([...tasks, newTask]);
      setNewTask('');
    }
  };

  const deleteTask = (index) => {
    setTasks(tasks.filter((task, i) => i !== index));
  };

  const editTask = (index) => {
    setEditing(index);
    setEditedTask(tasks[index]);
  };

  const saveTask = () => {
    if (editing !== null) {
      const newTasks = [...tasks];
      newTasks[editing] = editedTask;
      setTasks(newTasks);
      setEditing(null);
    }
  };

  return (
    <div>
      <input type='text' value={newTask} onChange={(e) => setNewTask(e.target.value)} />
      <button onClick={addTask}>Add Task</button>
      <ul>
        {tasks.map((task, index) => (
          <li key={index}>
            {editing === index ? (
              <input type='text' value={editedTask} onChange={(e) => setEditedTask(e.target.value)} />
            ) : (
              <span>{task}</span>
            )}
            {editing === index ? (
              <button onClick={saveTask}>Save</button>
            ) : (
              <>
                <button onClick={() => editTask(index)}>Edit</button>
                <button onClick={() => deleteTask(index)}>Delete</button>
              </>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default TodoList;