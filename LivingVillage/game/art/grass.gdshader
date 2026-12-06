shader_type spatial;
render_mode cull_disabled;

void vertex() {
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float sway = sin(TIME * 1.3 + world.x * 0.7 + world.z * 0.4);
	VERTEX.x += sway * VERTEX.y * VERTEX.y * 0.15;
}

void fragment() {
	ALBEDO = mix(vec3(0.24, 0.30, 0.13), vec3(0.46, 0.49, 0.24), UV.y) * COLOR.rgb;
	ROUGHNESS = 0.95;
}
