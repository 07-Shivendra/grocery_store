const mongoose = require('mongoose');

const userSchema = new mongoose.Schema(
  {
    name: {
      type: String,
      required: true,
    },
    email: {
      type: String,
      required: true,
      unique: true, // Ensures no two users can use the same email
    },
    password: {
      type: String,
      required: true,
    },
    role: {
      type: String,
      default: 'customer', // Automatically makes them a regular customer
    },
  },
  {
    timestamps: true, // Automatically adds 'createdAt' and 'updatedAt' dates
  }
);

module.exports = mongoose.model('User', userSchema);