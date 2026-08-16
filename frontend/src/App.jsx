import React, { useState, useEffect } from 'react';
import axios from 'axios';

function App() {
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState([]);

  // Auth state
  const [user, setUser] = useState(null);
  const [isRegistering, setIsRegistering] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');

  // Fetch products
  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await axios.get('/api/products');
        setProducts(response.data);
      } catch (error) {
        console.error("Error fetching products:", error);
      }
    };
    fetchProducts();
  }, []);

  // Handle Login / Register Submit
  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage('');
    try {
      if (isRegistering) {
        const response = await axios.post('/api/auth/register', { name, email, password });
        setUser(response.data);
        setMessage('Registration successful!');
      } else {
        const response = await axios.post('/api/auth/login', { email, password });
        setUser(response.data);
        setMessage('Logged in successfully!');
      }
    } catch (error) {
      setMessage(error.response?.data?.message || 'An error occurred');
    }
  };

  // Add item to cart function
  const addToCart = (product) => {
    const existingItem = cart.find((item) => item._id === product._id);
    if (existingItem) {
      setCart(
        cart.map((item) =>
          item._id === product._id ? { ...item, qty: item.qty + 1 } : item
        )
      );
    } else {
      setCart([...cart, { ...product, qty: 1 }]);
    }
  };

  const totalPrice = cart.reduce((acc, item) => acc + item.price * item.qty, 0).toFixed(2);

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '20px', fontFamily: 'sans-serif' }}>
      <h1>🛒 Welcome to the Grocery Store!</h1>

      {/* Authentication Section */}
      <div style={{ border: '1px solid #ccc', borderRadius: '6px', padding: '16px', marginBottom: '20px' }}>
        {user ? (
          <div>
            <h3>Welcome back, {user.name || 'Customer'}!</h3>
            <p>Email: {user.email}</p>
            <button
              onClick={() => setUser(null)}
              style={{ background: '#dc3545', color: 'white', border: 'none', padding: '6px 12px', borderRadius: '4px', cursor: 'pointer' }}
            >
              Logout
            </button>
          </div>
        ) : (
          <div>
            <h3>{isRegistering ? 'Create an Account' : 'Log In'}</h3>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '10px', maxWidth: '300px' }}>
              {isRegistering && (
                <input
                  type="text"
                  placeholder="Name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  style={{ padding: '8px' }}
                />
              )}
              <input
                type="email"
                placeholder="Email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                style={{ padding: '8px' }}
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                style={{ padding: '8px' }}
              />
              <button
                type="submit"
                style={{ background: '#007bff', color: 'white', border: 'none', padding: '8px 12px', borderRadius: '4px', cursor: 'pointer' }}
              >
                {isRegistering ? 'Register' : 'Log In'}
              </button>
            </form>

            <p style={{ marginTop: '10px' }}>
              {isRegistering ? 'Already have an account?' : "Don't have an account?"}{' '}
              <button
                onClick={() => setIsRegistering(!isRegistering)}
                style={{ background: 'none', border: 'none', color: '#007bff', cursor: 'pointer', textDecoration: 'underline' }}
              >
                {isRegistering ? 'Log In' : 'Register here'}
              </button>
            </p>

            {message && <p>{message}</p>}
          </div>
        )}
      </div>

      {/* Cart Summary Section */}
      <div style={{ border: '1px solid #ccc', borderRadius: '6px', padding: '16px', marginBottom: '20px' }}>
        <h2>
          Your Shopping Cart ({cart.reduce((acc, item) => acc + item.qty, 0)} items)
        </h2>

        {cart.length === 0 ? (
          <p>Your cart is empty.</p>
        ) : (
          <div>
            <ul>
              {cart.map((item) => (
                <li key={item._id}>
                  {item.name} x {item.qty} - ${(item.price * item.qty).toFixed(2)}
                </li>
              ))}
            </ul>
            <h3>Total: ${totalPrice}</h3>
          </div>
        )}
      </div>

      {/* Products Inventory */}
      <h2>Products Inventory:</h2>

      <ul>
        {products.map((product) => (
          <li key={product._id} style={{ marginBottom: '10px' }}>
            <h3>{product.name}</h3>
            <p>{product.description}</p>
            <p>${product.price}</p>
            <button
              onClick={() => addToCart(product)}
              style={{
                background: '#28a745',
                color: 'white',
                border: 'none',
                padding: '8px 12px',
                borderRadius: '4px',
                cursor: 'pointer'
              }}
            >
              Add to Cart
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default App;