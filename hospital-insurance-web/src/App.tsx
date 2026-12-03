import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<div className="p-8 text-medical-blue font-sans">THE CURE – Login</div>} />
        <Route path="/register" element={<div className="p-8 font-sans">THE CURE – Register</div>} />
        <Route path="/hospital/*" element={<div className="p-8 font-sans">Hospital Dashboard</div>} />
        <Route path="/insurance/*" element={<div className="p-8 font-sans">Insurance Dashboard</div>} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
