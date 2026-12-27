import './App.css'
import SensorCard from './components/SensorCard';

function App(){

  const sensors = [
    {id:1, name: "Soil Moisture",reading: 42, unit:"%"},
    {id:2, name: "Temperature",reading: 77, unit:"F"},
    {id:3, name: "Humidity",reading: 42, unit:"%"},
    {id:4, name: "Light",reading: 850, unit:"lux"},
  ]

  return (
    <div className='sensor-grid'>
     {sensors.map((sensor) => (
      <SensorCard
        key={sensor.id}
        name={sensor.name}
        reading={sensor.reading}
        unit={sensor.unit}
      />
     ))}
    </div>
  );
}

export default App;