const express = require('express');
const Product = require('../models/product'); // Uses your product blueprint
const router = express.Router();

// @route   GET /api/products
// @desc    Fetch all grocery products
router.get('/', async (req, res) => {
  try {
    const products = await Product.find({});
    res.json(products);
  } catch (error) {
    res.status(500).json({ message: 'Server Error fetching products' });
  }
});

// @route   GET /api/products/:id
// @desc    Fetch a single product by its ID
router.get('/:id', async (req, res) => {
  try {
    const product = await Product.findById(req.params.id);
    if (product) {
      res.json(product);
    } else {
      res.status(404).json({ message: 'Product not found' });
    }
  } catch (error) {
    res.status(500).json({ message: 'Server Error fetching product' });
  }
});

module.exports = router;