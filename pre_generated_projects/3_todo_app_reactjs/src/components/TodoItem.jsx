import React from 'react';
import './TodoItem.css';

const TodoItem = ({ todo, handleToggle, handleRemove, currentUser }) => {
  const { id, text, completed, reminded } = todo;
  const isOwner = currentUser && currentUser.id === todo.ownerId;

  return (
    <div className="todo-item">
      <input
        type="checkbox"
        checked={completed}
        onChange={() => handleToggle(id)}
        disabled={!isOwner}
      />
      <span className={completed ? 'completed' : ''}>{text}</span>
      {reminded && <span className="reminder">Reminder: {new Date(reminded).toLocaleTimeString()}</span>}
      {isOwner && (
        <button onClick={() => handleRemove(id)}>Remove</button>
      )}
    </div>
  );
};

export default TodoItem;
