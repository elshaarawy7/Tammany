# First Aid and Nearby Facilities - Backend

ASP.NET Core (.NET 10) backend that returns nearby hospitals and clinics based on the user's location, using OpenStreetMap data (free, no API key).

## Live API

- Base URL: https://tammany-production-6d0541ee.up.railway.app
- Swagger UI (Scalar): https://tammany-production-6d0541ee.up.railway.app/scalar/v1

## Tech Stack

| Layer | Technology |
|---|---|
| API | ASP.NET Core (.NET 10) Web API |
| Data source | OpenStreetMap via Overpass API |
| Docs | Scalar (OpenAPI) |
| Caching | IMemoryCache (10 minutes) |

## Requirements

- .NET 10 SDK (or .NET 8+)
- Internet connection (data is fetched from the public Overpass API)

## Getting Started

1. Clone the repository:

    git clone https://github.com/elshaarawy7/Tammany.git
    cd Tammany/backend/FirstAidApi

2. Run the API:

    dotnet run

3. Open the Scalar docs in the browser:

    http://localhost:5295/scalar/v1

## Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/facilities/nearby | Returns hospitals or clinics near a location, sorted by distance |

### Query Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| lat | double | Yes | - | Latitude (-90 to 90) |
| lng | double | Yes | - | Longitude (-180 to 180) |
| radiusMeters | int | No | 5000 | Search radius in meters (1 to 20000) |
| type | string | No | hospital | `hospital` or `doctor` |

### Example Request

    GET /api/facilities/nearby?lat=24.0889&lng=32.8998&type=hospital

### Example Response

    [
      {
        "name": "Aswan Health Insurance Hospital",
        "type": "hospital",
        "address": null,
        "phone": null,
        "lat": 24.06258,
        "lng": 32.8847685,
        "distanceMeters": 3301
      }
    ]

## Errors

| Status | Cause |
|---|---|
| 400 Bad Request | Invalid latitude, longitude, or radius |
| 502 Bad Gateway | Overpass service is unavailable (retried automatically before failing) |

## Notes

- Data comes from OpenStreetMap, so some fields (address, phone) may be empty, especially in Aswan.
- The public Overpass server may be busy. The API retries with increasing delays.
- Results are cached in memory for 10 minutes.
- See `sample-response.json` for a full example response.
