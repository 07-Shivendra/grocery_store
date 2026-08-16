const express = require('express');
const router = express.Router();
const Order = require('../models/order'); // Matches your order model
const { protect } = require('../middleware/authMiddleware');

// @route   POST /api/orders
// @desc    Create a new order
// @access  Private (Requires JWT Token)
router.post('/', protect, async (req, res) => {
  try {
    const { orderItems, totalPrice } = req.body;

    if (!orderItems || orderItems.length === 0) {
      return res.status(400).json({ message: 'No order items provided' });
    }

    const order = new Order({
      user: req.user._id, // Got automatically from the protect middleware
      orderItems,
      totalPrice,
    });

    const createdOrder = await order.save();
    res.status(201).json(createdOrder);
  } catch (error) {
    res.status(500).json({ message: 'Server error creating order', error: error.message });
  }
});

// @route   GET /api/orders/myorders
// @desc    Get orders of the logged-in user
// @access  Private (Requires JWT Token)
router.get('/myorders', protect, async (req, res) => {
  try {
    const orders = await Order.find({ user: req.user._id });
    res.json(orders);
  } catch (error) {
    res.status(500).json({ message: 'Server error fetching orders' });
  }
});

module.exports = router;