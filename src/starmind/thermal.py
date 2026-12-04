"""
Orbital thermal model for the StarMind radiator.

What this file does
-------------------
1. Computes how much heat a flat radiator can reject in low Earth orbit,
   accounting for sunlight, Earth's reflected light (albedo) and Earth's own
   infrared glow.
2. Estimates how the radiator temperature swings over an orbit (the "transient"
   response), because the radiator has thermal mass and doesn't change
   temperature instantly.

How this file is organised
--------------------------
- Constants and small helper functions at the top.
- run_orbital_thermal_sim(): the physics. It does NOT print or plot anything;
  it just returns the results. This makes it easy to test.
- print_summary() and plot_results(): presentation only.
- main(): asks the user for a beta angle and ties everything together.

Original draft written with Gemini; reviewed and restructured with Claude.
"""

import math
from dataclasses import dataclass

import numpy as np

# ---------------------------------------------------------------------------
# Physical constants
# ---------------------------------------------------------------------------
SIGMA = 5.670374419e-8      # Stefan-Boltzmann constant, W/(m^2 K^4)
MU_EARTH = 3.986004418e14   # Earth's gravitational parameter, m^3/s^2
R_EARTH_M = 6371e3          # Mean Earth radius, m
SOLAR_FLUX = 1361.0         # Solar constant at Earth's distance, W/m^2
EARTH_ALBEDO = 0.30         # Fraction of sunlight Earth reflects (average)
EARTH_IR_EMISSION = 237.0   # Earth's average infrared emission, W/m^2
SPACE_TEMP_K = 3.0          # Deep-space background temperature, K


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def earth_view_factor_tilted(nadir_angle_deg, altitude_km, r_earth_km=6371.0):
    """Fraction of a flat surface's view that is filled by the Earth.

    nadir_angle_deg is the angle between the surface normal and straight down
    (toward Earth's center). 0 = facing Earth, 180 = facing deep space.
    """
    h = r_earth_km / (r_earth_km + altitude_km)
    rho = math.asin(h)  # Angular radius of Earth as seen from the satellite
    beta = math.radians(nadir_angle_deg % 360.0)
    if beta > math.pi:
        beta = 2.0 * math.pi - beta
    if beta <= (math.pi / 2.0) - rho:
        return (h ** 2) * math.cos(beta)
    if beta >= (math.pi / 2.0) + rho:
        return 0.0
    sqrt_1_h2 = math.sqrt(max(0.0, 1.0 - h**2))
    sqrt_h2_cos2 = math.sqrt(max(0.0, h**2 - math.cos(beta)**2))
    arg1 = max(-1.0, min(1.0, -sqrt_1_h2 / (h * math.tan(beta))))
    arg2 = max(-1.0, min(1.0, sqrt_h2_cos2 / math.sin(beta)))
    return (math.acos(arg1) * (h ** 2) * math.cos(beta)
            + math.asin(arg2) - sqrt_1_h2 * sqrt_h2_cos2) / math.pi


def eclipse_half_angle(beta_rad, earth_angular_radius_rad):
    """Half-width (radians) of the eclipse, measured from orbit midnight.

    The satellite is in Earth's shadow when its angle from the anti-sun point
    is less than this value. Returns 0.0 if the orbit never enters shadow
    (which happens at high beta angles).

    Geometry: cos(half_angle) = cos(rho) / cos(beta), where rho is the angular
    radius of the Earth seen from the satellite.

    (The first draft used sqrt(1 - (sin(rho)/cos(beta))^2), which is only
    correct at beta = 0. That was the bug fixed in this version.)
    """
    if abs(beta_rad) >= earth_angular_radius_rad:
        return 0.0
    cos_half = math.cos(earth_angular_radius_rad) / math.cos(beta_rad)
    return math.acos(min(1.0, cos_half))


# ---------------------------------------------------------------------------
# Results container
# ---------------------------------------------------------------------------
@dataclass
class ThermalResult:
    """Everything the simulation produces, bundled together.

    A dataclass is just a tidy way to group named values. You access them
    like result.period_min or result.t_trace_c.
    """
    beta_angle_deg: float
    altitude_km: float
    track_sun_yaw: bool
    rad_area_m2: float
    dt_total: float
    period_min: float
    eclipse_min: float
    peak_sun_w_m2: float
    peak_albedo_w_m2: float
    min_net_q: float
    avg_net_q: float
    max_net_q: float
    area_worst_case_m2: float
    area_orbit_avg_m2: float
    radiator_limit_c: float
    nu_deg: np.ndarray       # Orbit position at each step, degrees
    t_trace_c: np.ndarray    # Radiator temperature over the final orbit, C
    eclipse_mask: np.ndarray  # True where the satellite is in eclipse


# ---------------------------------------------------------------------------
# The physics
# ---------------------------------------------------------------------------
def run_orbital_thermal_sim(
    beta_angle_deg,             # Sun-orbit-plane angle (-90 to +90 degrees)
    power_w=175e3,
    altitude_km=700.0,
    rad_nadir_angle_deg=90.0,   # 90 = vertical blade, 0/180 = horizontal plate
    track_sun_yaw=True,         # True = radiator rotates to stay edge-on to Sun
    t_junction_limit_c=95.0,
    dt_total=30.0,              # Temperature drop from GPU junction to radiator, K
    emissivity=0.90,
    solar_absorptivity=0.15,
    rad_mass_kg=975.0,
    coolant_mass_kg=45.0,
    server_mass_kg=520.0,
    rad_area_m2=150.0,
    steps=720,
):
    """Simulate one orbit's heat balance and a multi-orbit temperature trace.

    Returns a ThermalResult. Prints and plots nothing.
    """
    r_orbit = R_EARTH_M + altitude_km * 1e3
    period_s = 2.0 * math.pi * math.sqrt(r_orbit ** 3 / MU_EARTH)
    dt_s = period_s / steps
    rho = math.asin(R_EARTH_M / r_orbit)
    beta = math.radians(beta_angle_deg)

    nu_eclipse_half = eclipse_half_angle(beta, rho)

    # Total heat capacity (J/K): mass x specific heat for each component
    c_th_j_k = (rad_mass_kg * 900.0) + (coolant_mass_kg * 4700.0) + (server_mass_kg * 600.0)

    f_earth_front = earth_view_factor_tilted(rad_nadir_angle_deg, altitude_km)
    f_earth_back = earth_view_factor_tilted(180.0 - rad_nadir_angle_deg, altitude_km)
    tilt = math.radians(rad_nadir_angle_deg)

    # Design-point emission: radiator at (junction limit - dt_total)
    t_rad_design_k = (t_junction_limit_c - dt_total) + 273.15
    q_emitted_design = emissivity * SIGMA * (t_rad_design_k**4 - SPACE_TEMP_K**4)

    # Orbit position: nu = 0 is sub-solar noon, nu = pi is midnight
    nu_vals = np.linspace(0, 2.0 * math.pi, steps, endpoint=False)
    q_ir_arr = np.zeros(steps)
    q_alb_arr = np.zeros(steps)
    q_sun_arr = np.zeros(steps)
    net_rejections_design = np.zeros(steps)
    eclipse_mask = np.zeros(steps, dtype=bool)

    for i, nu in enumerate(nu_vals):
        angle_from_midnight = abs((nu % (2.0 * math.pi)) - math.pi)
        in_eclipse = angle_from_midnight < nu_eclipse_half
        eclipse_mask[i] = in_eclipse

        cos_psi = math.cos(beta) * math.cos(nu)   # Sun angle from local vertical
        sx = -math.cos(beta) * math.sin(nu)
        sz = -math.cos(beta) * math.cos(nu)

        if track_sun_yaw:
            cos_inc_front = math.cos(tilt) * sz
        else:
            nx = math.sin(tilt)
            nz = math.cos(tilt)
            cos_inc_front = nx * sx + nz * sz

        if in_eclipse:
            q_sun_f, q_sun_b = 0.0, 0.0
        else:
            q_sun_f = SOLAR_FLUX * solar_absorptivity * max(0.0, cos_inc_front)
            q_sun_b = SOLAR_FLUX * solar_absorptivity * max(0.0, -cos_inc_front)

        # Albedo is zero on the night side because max(0, cos_psi) clamps it.
        # This is a simple first-pass model, not a full albedo calculation.
        q_alb_unit = solar_absorptivity * SOLAR_FLUX * EARTH_ALBEDO * max(0.0, cos_psi)
        q_ir_unit = emissivity * EARTH_IR_EMISSION

        q_ir_arr[i] = q_ir_unit * (f_earth_front + f_earth_back)
        q_alb_arr[i] = q_alb_unit * (f_earth_front + f_earth_back)
        q_sun_arr[i] = q_sun_f + q_sun_b

        q_abs_total = q_ir_arr[i] + q_alb_arr[i] + q_sun_arr[i]
        net_rejections_design[i] = (2.0 * q_emitted_design) - q_abs_total

    # Steady-state sizing metrics
    eclipse_min = (np.sum(eclipse_mask) / steps) * (period_s / 60.0)
    min_net_q = float(np.min(net_rejections_design))
    avg_net_q = float(np.mean(net_rejections_design))
    max_net_q = float(np.max(net_rejections_design))

    # Transient integration over 5 orbits; we keep only the last orbit
    t_rad_k = t_rad_design_k
    t_trace_c = np.zeros(steps)
    for orbit in range(5):
        for i in range(steps):
            q_emit_both = 2.0 * emissivity * SIGMA * (t_rad_k**4 - SPACE_TEMP_K**4)
            q_abs_both = q_ir_arr[i] + q_alb_arr[i] + q_sun_arr[i]
            q_rejected_w = (q_emit_both - q_abs_both) * rad_area_m2
            t_rad_k += ((power_w - q_rejected_w) / c_th_j_k) * dt_s
            if orbit == 4:
                t_trace_c[i] = t_rad_k - 273.15

    return ThermalResult(
        beta_angle_deg=beta_angle_deg,
        altitude_km=altitude_km,
        track_sun_yaw=track_sun_yaw,
        rad_area_m2=rad_area_m2,
        dt_total=dt_total,
        period_min=period_s / 60.0,
        eclipse_min=eclipse_min,
        peak_sun_w_m2=float(np.max(q_sun_arr)),
        peak_albedo_w_m2=float(np.max(q_alb_arr)),
        min_net_q=min_net_q,
        avg_net_q=avg_net_q,
        max_net_q=max_net_q,
        area_worst_case_m2=power_w / min_net_q,
        area_orbit_avg_m2=power_w / avg_net_q,
        radiator_limit_c=t_junction_limit_c - dt_total,
        nu_deg=np.degrees(nu_vals),
        t_trace_c=t_trace_c,
        eclipse_mask=eclipse_mask,
    )


# ---------------------------------------------------------------------------
# Presentation: printing and plotting
# ---------------------------------------------------------------------------
def print_summary(r):
    """Print a text summary of a ThermalResult."""
    print(f"=== ORBITAL PASS: Beta = {r.beta_angle_deg:.1f}° | "
          f"Alt = {r.altitude_km:.1f} km | Sun-Track = {r.track_sun_yaw} ===")
    print(f"Orbital Period:             {r.period_min:.1f} min | "
          f"Eclipse Duration: {r.eclipse_min:.1f} min")
    print(f"Peak Direct Sun Absorbed:   {r.peak_sun_w_m2:.1f} W/m² | "
          f"Peak Albedo Absorbed: {r.peak_albedo_w_m2:.1f} W/m²")
    print(f"Net Rejection (Min/Avg/Max): {r.min_net_q:.1f} / {r.avg_net_q:.1f} / {r.max_net_q:.1f} W/m²")
    print(f"Radiator Size (Worst-Case): {r.area_worst_case_m2:.1f} m² "
          f"(Orbit-Avg: {r.area_orbit_avg_m2:.1f} m²)")
    print(f"Transient Temp ({r.rad_area_m2:.0f} m²):    "
          f"{r.t_trace_c.min():.1f}°C to {r.t_trace_c.max():.1f}°C "
          f"(Peak GPU: {r.t_trace_c.max() + r.dt_total:.1f}°C)\n")


def plot_results(fixed, tracked):
    """Plot radiator temperature for the fixed and sun-tracking cases."""
    import matplotlib.pyplot as plt  # Imported here so tests don't need a display

    fig, ax = plt.subplots(figsize=(10, 4.5))
    nu_deg = fixed.nu_deg
    ecl_idx = np.where(fixed.eclipse_mask)[0]
    if len(ecl_idx) > 0:
        ax.axvspan(nu_deg[ecl_idx[0]], nu_deg[ecl_idx[-1]], color='#2c3e50', alpha=0.15,
                   label=f'Earth Eclipse ({fixed.eclipse_min:.1f} min)')

    limit = fixed.radiator_limit_c
    ax.plot(nu_deg, fixed.t_trace_c, color='#c0392b', linewidth=2.5,
            label='Fixed Blade (track_sun_yaw=False)')
    ax.plot(nu_deg, tracked.t_trace_c, color='#16a085', linewidth=2.5,
            label='Sun-Tracking Yaw Gimbal (track_sun_yaw=True)')
    ax.axhline(limit, color='#7f8c8d', linestyle='--', linewidth=1.3,
               label=f'Design Limit ({limit:.0f}°C Radiator / {limit + fixed.dt_total:.0f}°C GPU)')

    ax.set_ylabel('Radiator Surface Temp (°C)', fontsize=11, fontweight='bold')
    ax.set_xlabel('Orbital Position / True Anomaly ν (Degrees from Sub-Solar Noon)',
                  fontsize=11, fontweight='bold')
    ax.set_title(f'Radiator Transient Response at β = {fixed.beta_angle_deg:.1f}° '
                 f'({fixed.altitude_km:.0f} km LEO, {fixed.rad_area_m2:.0f} m²)',
                 fontsize=12, fontweight='bold')
    ax.set_xlim(0, 360)
    ax.set_xticks([0, 45, 90, 135, 180, 225, 270, 315, 360])
    ax.set_xticklabels(['0°\n(Noon)', '45°', '90°\n(Dusk)', '135°', '180°\n(Midnight)',
                        '225°', '270°\n(Dawn)', '315°', '360°\n(Noon)'])

    y_min = min(fixed.t_trace_c.min(), tracked.t_trace_c.min()) - 2.0
    y_max = max(fixed.t_trace_c.max(), tracked.t_trace_c.max(), limit + 1.0) + 2.0
    ax.set_ylim(y_min, y_max)

    ax.grid(True, linestyle='--', alpha=0.4)
    ax.legend(loc='upper right', fontsize=9.5)
    plt.tight_layout()
    plt.show()


# ---------------------------------------------------------------------------
# Interactive entry point
# ---------------------------------------------------------------------------
def main():
    raw_beta = input("Enter orbital solar Beta angle in degrees (-90 to 90) [default 0.0]: ").strip()
    user_beta = float(raw_beta) if raw_beta else 0.0
    user_beta = max(-90.0, min(90.0, user_beta))
    print()

    fixed = run_orbital_thermal_sim(beta_angle_deg=user_beta, track_sun_yaw=False)
    tracked = run_orbital_thermal_sim(beta_angle_deg=user_beta, track_sun_yaw=True)
    print_summary(fixed)
    print_summary(tracked)
    plot_results(fixed, tracked)


# This block only runs when you execute this file directly
# (python thermal.py). It does NOT run when another file imports from it.
if __name__ == "__main__":
    main()
