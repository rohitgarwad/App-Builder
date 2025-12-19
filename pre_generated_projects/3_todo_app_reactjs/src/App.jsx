import React, { useState, useEffect } from 'react';
import axios from 'axios';

function App() {
  const [tasks, setTasks] = useState([]);
  const [newTask, setNewTask] = useState('');
  const [user, setUser] = useState(null);

  useEffect(() => {
    const storedUser = localStorage.getItem('user');
    if (storedUser) {
      setUser(JSON.parse(storedUser));
    }
  }, []);

  const handleLogin = () => {
    // Implement login logic here
  };

  const handleLogout = () => {
    localStorage.removeItem('user');
    setUser(null);
  };

  const handleTaskCreate = () => {
    if (newTask) {
      axios.post('/tasks', { task: newTask })
        .then((response) => {
          setTasks([...tasks, response.data]);
          setNewTask('');
        })
        .catch((error) => {
          console.error(error);
        });
    }
  };

  const handleTaskEdit = (task) => {
    axios.put('/tasks/' + task.id, { task: task.text })
      .then((response) => {
        setTasks(tasks.map((t) => (t.id === task.id ? response.data : t)));
      })
      .catch((error) => {
        console.error(error);
      });
  };

  const handleTaskDelete = (task) => {
    axios.delete('/tasks/' + task.id)
      .then(() => {
        setTasks(tasks.filter((t) => t.id !== task.id));
      })
      .catch((error) => {
        console.error(error);
      });
  };

  return (
    <div>
      {user ? (
        <div>
          <h1>Task List</h1>
          <ul>
            {tasks.map((task) => (
              <li key={task.id}>
                <input type='text' value={task.text} onChange={(e) => handleTaskEdit({ ...task, text: e.target.value })} />
                <button onClick={() => handleTaskDelete(task)}>Delete</button>
              </li>
            ))}
          </ul>
          <input type='text' value={newTask} onChange={(e) => setNewTask(e.target.value)} />
          <button onClick={handleTaskCreate}>Create Task</button>
          <button onClick={handleLogout}>Logout</button>
        </div>
      ) : (
        <div>
          <h1>Login</h1>
          <button onClick={handleLogin}>Login</button>
        </div>
      )}
    </div>
  );
}

export default App;