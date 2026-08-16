const mongoose = require('mongoose');
const dotenv = require('dotenv');
const Product = require('./models/product'); // Make sure this matches your file name (e.g., 'product' or 'Product')
const products = require('./data/products');

// Load environment variables so we can securely access the database link
dotenv.config();

// Connect to MongoDB
mongoose.connect(process.env.MONGO_URI)
  .then(async () => {
    console.log('MongoDB Connected for Seeding...');
    
    // Clear out any old data to prevent duplicates
    await Product.deleteMany();
    
    // Insert the new sample groceries
    await Product.insertMany(products);
    
    console.log('Groceries Imported Successfully!');
    process.exit(); // Closes the script automatically when done
  })
  .catch((error) => {
    console.error('Error importing data:', error);
    process.exit(1);
  });