import './App.css'
import SensorCard from './components/SensorCard';
import { useState, useEffect } from 'react';
import { fetchWeatherData } from './services/noaa';
import type { WeatherRecord } from './services/noaa';

function App(){

  const [station, setStation] = useState('USW00003894')
  const [startDate, setStartDate] = useState("2024-06-01");
  const [endDate, setEndDate] = useState("2024-06-07");

  const [weather, setWeather] = useState<WeatherRecord[]>([]);

  const sensors = [
    {id:1, name: "Soil Moisture",reading: 42, unit:"%"},
    {id:2, name: "Temperature",reading: 77, unit:"F"},
    {id:3, name: "Humidity",reading: 42, unit:"%"},
    {id:4, name: "Light",reading: 850, unit:"lux"},
  ]

  async function handleSearch() {
    try {
      const data = await fetchWeatherData(
        station, startDate, endDate
      );

      setWeather(data);
    } catch (error) {
      console.error(error);
    }
  }


  return (
     <>
    <div className="weather-controls">

    <h2>Historical Weather Explorer</h2>

    <label>Weather Station</label>
    <select
      value={station}
      onChange={(e) => setStation(e.target.value)}
    >
      <option value="USW00003894">Outlaw Field, TN</option>
      <option value="USC00375270">North Foster, RI</option>
      <option value="USW00012815">Orlando, FL</option>
    </select>

    <label>Start Date</label>
    <input
      type="date"
      value={startDate}
      onChange={(e) => setStartDate(e.target.value)}
    />

    <label>End Date</label>
    <input
      type="date"
      value={endDate}
      onChange={(e) => setEndDate(e.target.value)}
    />

    <button
      onClick={handleSearch}
      disabled={!startDate || !endDate || startDate > endDate}
    >
      Get Weather Data
    </button>

  </div>

 
    <div className="sensor-grid">
      {sensors.map((sensor) => (
        <SensorCard
          key={sensor.id}
          name={sensor.name}
          reading={sensor.reading}
          unit={sensor.unit}
        />
      ))}
    </div>

    <div className="weather-history">
      <h2>Historical Weather</h2>

      {weather.map((record) => (
        <div key={record.DATE}>
          <p>
            {record.DATE} | High: {record.TMAX}°F |
            Low: {record.TMIN}°F |
            Precipitation: {record.PRCP} in
          </p>
        </div>
      ))}
    </div>
  </>
);
}

export default App;