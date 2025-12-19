const express = require('express');
const router = express.Router();

// Task model
const Task = require('../models/Task');

// Create task
router.post('/', async (req, res) => {
    try {
        const task = new Task(req.body);
        await task.save();
        res.send(task);
    } catch (err) {
        res.status(500).send(err);
    }
});

// Get all tasks
router.get('/', async (req, res) => {
    try {
        const tasks = await Task.find();
        res.send(tasks);
    } catch (err) {
        res.status(500).send(err);
    }
});

// Get task by id
router.get('/:id', async (req, res) => {
    try {
        const task = await Task.findById(req.params.id);
        if (!task) return res.status(404).send('Task not found');
        res.send(task);
    } catch (err) {
        res.status(500).send(err);
    }
});

// Edit task
router.put('/:id', async (req, res) => {
    try {
        const task = await Task.findByIdAndUpdate(req.params.id, req.body, { new: true });
        if (!task) return res.status(404).send('Task not found');
        res.send(task);
    } catch (err) {
        res.status(500).send(err);
    }
});

// Delete task
router.delete('/:id', async (req, res) => {
    try {
        const task = await Task.findByIdAndDelete(req.params.id);
        if (!task) return res.status(404).send('Task not found');
        res.send(task);
    } catch (err) {
        res.status(500).send(err);
    }
});

// Set due date
router.patch('/:id/dueDate', async (req, res) => {
    try {
        const task = await Task.findByIdAndUpdate(req.params.id, { dueDate: req.body.dueDate }, { new: true });
        if (!task) return res.status(404).send('Task not found');
        res.send(task);
    } catch (err) {
        res.status(500).send(err);
    }
});

module.exports = router;
