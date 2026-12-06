using System.Globalization;
using System.Text.Json;
using Microsoft.Extensions.Caching.Memory;

namespace FirstAidApi.Services;

public record FacilityDto(
    string Name,
    string Type,
    string? Address,
    string? Phone,
    double Lat,
    double Lng,
    double DistanceMeters);

public class OverpassService
{
    private const string OverpassUrl = "https://overpass-api.de/api/interpreter";
    private readonly HttpClient _http;
    private readonly IMemoryCache _cache;

    public OverpassService(HttpClient http, IMemoryCache cache)
    {
        _http = http;
        _cache = cache;
        _http.DefaultRequestHeaders.Accept.Add(
            new System.Net.Http.Headers.MediaTypeWithQualityHeaderValue("application/json"));
        _http.DefaultRequestHeaders.UserAgent.ParseAdd("FirstAidApi/1.0 (graduation project)");
    }

    public async Task<List<FacilityDto>> GetNearbyAsync(double lat, double lng, int radiusMeters, string type)
    {
        // كاش: نفس المكان تقريباً ونفس النوع ونصف القطر يرجع من الذاكرة
        var cacheKey = $"{Math.Round(lat, 3).ToString(CultureInfo.InvariantCulture)}," +
                       $"{Math.Round(lng, 3).ToString(CultureInfo.InvariantCulture)}," +
                       $"{radiusMeters}," +
                       $"{type}";

        if (_cache.TryGetValue(cacheKey, out List<FacilityDto>? cached) && cached is not null)
            return cached;

        var amenityFilter = type == "doctor" ? "clinic|doctors" : "hospital";
        var latS = lat.ToString(CultureInfo.InvariantCulture);
        var lngS = lng.ToString(CultureInfo.InvariantCulture);

        var query = $@"
[out:json][timeout:25];
(
  node[""amenity""~""{amenityFilter}""](around:{radiusMeters},{latS},{lngS});
  way[""amenity""~""{amenityFilter}""](around:{radiusMeters},{latS},{lngS});
);
out center tags;";

        var json = await PostWithRetryAsync(query);
        using var doc = JsonDocument.Parse(json);

        var results = new List<FacilityDto>();

        foreach (var element in doc.RootElement.GetProperty("elements").EnumerateArray())
        {
            if (!element.TryGetProperty("tags", out var tags))
                continue;

            if (!tags.TryGetProperty("name", out var nameEl))
                continue;

            var name = nameEl.GetString();
            if (string.IsNullOrWhiteSpace(name))
                continue;

            double elLat, elLng;
            if (element.TryGetProperty("lat", out var latEl) && element.TryGetProperty("lon", out var lonEl))
            {
                elLat = latEl.GetDouble();
                elLng = lonEl.GetDouble();
            }
            else if (element.TryGetProperty("center", out var center))
            {
                elLat = center.GetProperty("lat").GetDouble();
                elLng = center.GetProperty("lon").GetDouble();
            }
            else
            {
                continue;
            }

            var address = BuildAddress(tags);
            var phone = tags.TryGetProperty("phone", out var phoneEl) ? phoneEl.GetString() : null;
            var amenity = tags.TryGetProperty("amenity", out var amenityEl) ? amenityEl.GetString() ?? type : type;

            results.Add(new FacilityDto(
                name,
                amenity,
                address,
                phone,
                elLat,
                elLng,
                HaversineMeters(lat, lng, elLat, elLng)));
        }

        var sorted = results.OrderBy(r => r.DistanceMeters).ToList();

        _cache.Set(cacheKey, sorted, TimeSpan.FromMinutes(10));

        return sorted;
    }

    private async Task<string> PostWithRetryAsync(string query)
    {
        const int maxAttempts = 4;
        var delay = TimeSpan.FromSeconds(2);

        for (int attempt = 1; ; attempt++)
        {
            using var content = new FormUrlEncodedContent(
                new[] { new KeyValuePair<string, string>("data", query) });

            using var response = await _http.PostAsync(OverpassUrl, content);

            if (response.IsSuccessStatusCode)
                return await response.Content.ReadAsStringAsync();

            var code = (int)response.StatusCode;
            if ((code == 429 || code >= 500) && attempt < maxAttempts)
            {
                await Task.Delay(delay);
                delay *= 2;
                continue;
            }

            response.EnsureSuccessStatusCode();
        }
    }

    private static string? BuildAddress(JsonElement tags)
    {
        var parts = new List<string>();
        if (tags.TryGetProperty("addr:street", out var street)) parts.Add(street.GetString()!);
        if (tags.TryGetProperty("addr:city", out var city)) parts.Add(city.GetString()!);
        return parts.Count == 0 ? null : string.Join(", ", parts);
    }

    private static double HaversineMeters(double lat1, double lon1, double lat2, double lon2)
    {
        const double R = 6371000;
        var dLat = (lat2 - lat1) * Math.PI / 180;
        var dLon = (lon2 - lon1) * Math.PI / 180;
        var a = Math.Sin(dLat / 2) * Math.Sin(dLat / 2) +
                Math.Cos(lat1 * Math.PI / 180) * Math.Cos(lat2 * Math.PI / 180) *
                Math.Sin(dLon / 2) * Math.Sin(dLon / 2);
        var c = 2 * Math.Atan2(Math.Sqrt(a), Math.Sqrt(1 - a));
        return Math.Round(R * c, 0);
    }
}
