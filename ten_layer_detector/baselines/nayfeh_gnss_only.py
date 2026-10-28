"""N1: Nayfeh-style receiver-only features: the 20 v3 features without any IMU, barometer or Galileo-difference input."""
EXCLUDE = ("imu_resid_mps2", "imu_resid_long_mps2", "imu_att_resid_mps2", "imu_att_resid_long_mps2", "baro_resid_m", "const_diff_m")


def columns(v3_columns):
    return [c for c in v3_columns if c not in EXCLUDE]
