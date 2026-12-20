# First Aid and Nearby Facilities - Backend

ASP.NET Core (.NET 10) backend that returns nearby hospitals and clinics based on the user's location, using OpenStreetMap data.

## Live API

- Base URL: https://tammany-production-6d0541ee.up.railway.app
- Swagger UI (Scalar): https://tammany-production-6d0541ee.up.railway.app/scalar/v1

## Requirements

- .NET 10 SDK (or .NET 8+)
- Internet connection (data is fetched from the Overpass API)

## Setup

cd backend/FirstAidApi
dotnet run

Then open http://localhost:5295/scalar/v1 in the browser.

## Endpoints

### GET /api/facilities/nearby

Query parameters:
- lat (required): latitude
- lng (required): longitude
- radiusMeters (optional, 1 to 20000, default 5000)
- type (optional, hospital or doctor, default hospital)

Example:
http://localhost:5295/api/facilities/nearby?lat=24.0889&lng=32.8998&type=hospital

Response: list of facilities sorted by distance (name, type, address, phone, lat, lng, distanceMeters).

## Notes

- Data comes from OpenStreetMap, so some fields (address, phone) may be empty, especially in Aswan.
- The public Overpass server may return 502 when busy. The API retries automatically.
- Results are cached in memory for 10 minutes.
- See sample-response.json for an example successful response.

## Errors

- 400 Bad Request: invalid coordinates or radius.
- 502 Bad Gateway: Overpass service unavailable.
