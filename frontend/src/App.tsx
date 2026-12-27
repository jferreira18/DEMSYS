import './App.css'
import { useState } from 'react';

function App(){
  const [moisture, setMoisture] = useState(42);
  

  return (
    <div className='sensor-card'>
      <h2>Soil Moisture</h2>
      <p className='reading'>{moisture}%</p>
      <p>Garden Node 001</p>
      <button onClick={() => setMoisture(moisture+1)}>
        Simulate Reading
      </button>
    </div>
  );
}

export default App;