interface SensorCardProps{
    name: string;
    reading: number;
    unit: string;
}



function SensorCard({name, reading, unit}: SensorCardProps){
    return (
       <div className="sensor-card">
        <h2> {name}</h2>
        <p className="reading">{reading}{unit}</p>
        <p>Garden Node</p>
       </div>
    );
}

export default SensorCard;