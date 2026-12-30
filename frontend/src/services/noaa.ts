export interface WeatherRecord {
    DATE: string;
    STATION: string;
    TMAX?: string;
    TMIN?: string;
    PRCP?: string;
}

export async function fetchWeatherData(
    station: string,
    startDate: string,
    endDate: string
): Promise<WeatherRecord[]> {

    const params = new URLSearchParams({
        dataset: "daily-summaries",
        stations: station,
        startDate: startDate,
        endDate: endDate,
        dataTypes: "TMAX, TMIN, PRCP",
        units: "standard",
        format: "json"
    });

    const url = 
    `https://www.ncei.noaa.gov/access/services/data/v1?${params}`;
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    const data = await response.json();

    return data
}