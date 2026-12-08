(function (root) {
  "use strict";
  const api = {
    cameraPosition(center, distance, yaw, pitch) {
      const horizontal = Math.cos(pitch) * distance;
      return {
        x: center.x + Math.sin(yaw) * horizontal,
        y: center.y + Math.sin(pitch) * distance,
        z: center.z + Math.cos(yaw) * horizontal
      };
    },
    heightToWorld(meters, metersPerWorld, exaggeration) {
      return Math.max(0, meters) / metersPerWorld * exaggeration;
    },
    viewWidth(distance, fov, aspect, metersPerWorld) {
      return 2 * distance * Math.tan(fov * Math.PI / 360) * aspect * metersPerWorld / 1000;
    }
  };
  if (typeof module !== "undefined") module.exports = api;
  else root.MapReviewMath = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
