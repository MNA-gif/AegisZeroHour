# Chapter 4: sun, sky, fog, rain, sea guard, navigation, music of the weather.
W = begin("world"); zone("Z_World", "W0")
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 6000), R(-42, 150)); c = sun.get_component_by_class(unreal.DirectionalLightComponent)
props(c, mobility=unreal.ComponentMobility.MOVABLE, forward_shading_priority=1, light_source_angle=1.2, dynamic_shadow_distance_movable_light=14000.0, volumetric_scattering_intensity=1.2); tag(sun, "Sun", "Lights")
sky = eas.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 3000)); props(sky.get_component_by_class(unreal.SkyLightComponent), mobility=unreal.ComponentMobility.MOVABLE, real_time_capture=True, intensity=1.0, lower_hemisphere_is_black=False); tag(sky, "SkyLight", "Lights")
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0))
props(fog.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=0.03, fog_height_falloff=0.08, fog_max_opacity=0.96, start_distance=300.0, fog_cutoff_distance=300000.0, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.5, volumetric_fog_distance=7000.0); tag(fog, "HeightFog", "Lights")
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)); ppv.set_editor_property("unbound", True); s = ppv.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=10.0, bloom_intensity=0.9, white_temp=6500.0, color_contrast=unreal.Vector4(1.05, 1.05, 1.05, 1.0), color_saturation=unreal.Vector4(1.03, 1.03, 1.05, 1.0), vignette_intensity=0.45).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
ppv.set_editor_property("settings", s); tag(ppv, "PostProcess", "Lights")
S["half"] = "Low"; dome = put("/Engine/BasicShapes/Sphere", 0, 0, 0, 0, 10000.0, "Lights", False, mat="/Game/Aegis/Materials/Sky/MI_Sky_Ch4", label="NightSky", shadow=False); dome.tags = list(dome.tags) + ["NightSky"]; S["half"] = None
wc = spawn(unreal.AegisWeatherController, -6000, -3000, 0, 0, "WeatherController"); wc.set_editor_property("tuning", L(DATA + "DA_WeatherTuning_Ch4"))
shift = spawn(unreal.AegisSkyShift, 0, 0, 9000, 0, "SkyShift")
props(shift, sun=sun, sky=sky, fog=fog, post=ppv, weather=wc,
      low=props(unreal.AegisSkyLook(), sun_intensity=1.6, sun_color=LC(0.55, 0.68, 1.0, 1), sun_angle=R(-42, 150), sky_intensity=3.6, sky_color=LC(0.62, 0.74, 1.0, 1), fog_density=0.022, fog_color=LC(0.012, 0.017, 0.028, 1), fog_height=-600.0, white_temp=6700.0, exposure=10.0, wetness=1.0, rain=1.0),
      high=props(unreal.AegisSkyLook(), sun_intensity=9.0, sun_color=LC(1.0, 0.70, 0.42, 1), sun_angle=R(-9, 180), sky_intensity=1.1, sky_color=LC(1.0, 0.93, 0.88, 1), fog_density=0.004, fog_color=LC(0.55, 0.36, 0.26, 1), fog_height=11000.0, white_temp=6200.0, exposure=10.0, wetness=0.0, rain=0.0))
for n, x, y, z, e in (("Dock", -9500, 0, -2300, (3600, 6000, 700)), ("Platform", 6100, 0, -1600, (12000, 7000, 900)), ("Clouds", 31500, 0, 10900, (12550, 7000, 500))):
    a = spawn(unreal.AegisSeaGuard, x, y, z, 0, "SeaGuard_" + n); a.water.set_box_extent(V(*e))
W.get_world_settings().set_editor_property("kill_z", -5000.0)
for i, (x, y, z, sx, sy, sz) in enumerate(((-7400, 0, -700, 2800, 1400, 1800), (-2000, 0, 300, 8200, 4600, 1000), (10100, 0, 300, 16400, 4600, 1000), (21000, 0, 12300, 5600, 3400, 900), (27300, 0, 12200, 10000, 5000, 700), (33100, 0, 12500, 2200, 1900, 1600), (38800, 0, 13100, 9800, 5000, 700))):
    n = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, V(x, y, z)); n.set_actor_scale3d(V(sx / 200, sy / 200, sz / 200)); tag(n, "NavMeshBounds_%d" % i, "Gameplay")
for rn in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.RecastNavMesh)]: rn.set_editor_property("runtime_generation", unreal.RuntimeGenerationType.DYNAMIC)
shift.preview_low(); done()
