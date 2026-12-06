using FirstAidApi.Services;
using Microsoft.AspNetCore.Mvc;

namespace FirstAidApi.Controllers;

[ApiController]
[Route("api/facilities")]
public class FacilitiesController : ControllerBase
{
    private readonly OverpassService _overpass;

    public FacilitiesController(OverpassService overpass)
    {
        _overpass = overpass;
    }

    [HttpGet("nearby")]
    public async Task<IActionResult> GetNearby(
        [FromQuery] double lat,
        [FromQuery] double lng,
        [FromQuery] int radiusMeters = 5000,
        [FromQuery] string type = "hospital")
    {
        if (lat < -90 || lat > 90 || lng < -180 || lng > 180)
            return BadRequest("Invalid coordinates.");

        if (radiusMeters <= 0 || radiusMeters > 20000)
            return BadRequest("radiusMeters must be between 1 and 20000.");

        try
        {
            var results = await _overpass.GetNearbyAsync(lat, lng, radiusMeters, type);
            return Ok(results);
        }
        catch (HttpRequestException ex)
        {
            Console.WriteLine("OVERPASS ERROR: " + ex.ToString());
            return StatusCode(502, "Overpass service is unavailable. Try again later.");
        }
    }
}
