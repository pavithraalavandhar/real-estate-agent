import pytest

from app.tools.commute_tool import _haversine_km, estimate_commute, SPEED_KMH


def test_haversine_km_zero_distance_for_same_point():
    assert _haversine_km(17.4, 78.3, 17.4, 78.3) == pytest.approx(0.0, abs=1e-9)


def test_haversine_km_known_distance_hyderabad_to_kondapur():
    # Hyderabad city center vs. Kondapur, roughly ~12-15km apart.
    dist = _haversine_km(17.3850, 78.4867, 17.4615, 78.3667)
    assert 10 < dist < 20


def test_estimate_commute_defaults_to_drive_mode():
    result = estimate_commute.invoke(
        {"origin_lat": 17.3850, "origin_lon": 78.4867, "dest_lat": 17.4615, "dest_lon": 78.3667}
    )
    assert result["mode"] == "drive"
    assert result["distance_km"] > 0
    assert result["estimated_minutes"] > 0


@pytest.mark.parametrize("mode", ["walk", "bike", "drive", "transit"])
def test_estimate_commute_supports_all_known_modes(mode):
    result = estimate_commute.invoke(
        {
            "origin_lat": 17.3850,
            "origin_lon": 78.4867,
            "dest_lat": 17.4000,
            "dest_lon": 78.4700,
            "mode": mode,
        }
    )
    assert result["mode"] == mode
    expected_minutes = round((result["distance_km"] / SPEED_KMH[mode]) * 60)
    assert result["estimated_minutes"] == expected_minutes


def test_estimate_commute_unknown_mode_falls_back_to_drive_speed():
    result = estimate_commute.invoke(
        {
            "origin_lat": 17.3850,
            "origin_lon": 78.4867,
            "dest_lat": 17.4000,
            "dest_lon": 78.4700,
            "mode": "teleport",
        }
    )
    drive_minutes = round((result["distance_km"] / SPEED_KMH["drive"]) * 60)
    assert result["estimated_minutes"] == drive_minutes


def test_estimate_commute_mode_is_case_insensitive():
    result = estimate_commute.invoke(
        {
            "origin_lat": 17.3850,
            "origin_lon": 78.4867,
            "dest_lat": 17.4000,
            "dest_lon": 78.4700,
            "mode": "WALK",
        }
    )
    assert result["mode"] == "walk"


def test_walk_is_slower_than_drive_for_the_same_route():
    walk = estimate_commute.invoke(
        {"origin_lat": 17.0, "origin_lon": 78.0, "dest_lat": 17.2, "dest_lon": 78.2, "mode": "walk"}
    )
    drive = estimate_commute.invoke(
        {"origin_lat": 17.0, "origin_lon": 78.0, "dest_lat": 17.2, "dest_lon": 78.2, "mode": "drive"}
    )
    assert walk["estimated_minutes"] > drive["estimated_minutes"]
