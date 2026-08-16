const jwt = require('jsonwebtoken');
const User = require('../models/user'); // Ensure this matches your file name exactly

const protect = async (req, res, next) => {
  let token;

  // Check if the request has a token in the authorization header
  if (req.headers.authorization && req.headers.authorization.startsWith('Bearer')) {
    try {
      // Get the token from the header (it looks like "Bearer ")
      token = req.headers.authorization.split(' ')[1];

      // Decode and verify the token
      const decoded = jwt.verify(token, process.env.JWT_SECRET);

      // Find the user in the database, but don't grab their password
      req.user = await User.findById(decoded.id).select('-password');

      next(); // Move on to the next piece of code
    } catch (error) {
      res.status(401).json({ message: 'Not authorized, token failed' });
    }
  }

  if (!token) {
    res.status(401).json({ message: 'Not authorized, no token' });
  }
};

module.exports = { protect };