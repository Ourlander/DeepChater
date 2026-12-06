using System;
using System.IO;
using System.Linq;
using NewEra.Strategy;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class MapBuild
{
    [MenuItem("NewEra/Build Strategic Map")]
    public static void Build()
    {
        var atlas = JsonUtility.FromJson<Atlas>(Resources.Load<TextAsset>("StrategicMap/atlas").text);
        atlas.Validate();
        var path = atlas.Route("loc_florence", "loc_rome", false);
        if (path == null || path.Count == 0) throw new Exception("Florence to Rome disconnected");
        if (atlas.Route("missing", "loc_rome", true) != null) throw new Exception("Invalid node accepted");
        if (atlas.Route("loc_florence", "loc_florence", false).Count != 0) throw new Exception("Self route");
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        new GameObject("StrategicMap", typeof(StrategicMap));
        var camera = new GameObject("Camera", typeof(Camera)).GetComponent<Camera>();
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = Color.black;
        Directory.CreateDirectory("Assets/NewEra/Scenes");
        EditorSceneManager.SaveScene(scene, "Assets/NewEra/Scenes/StrategicMap.unity");
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(scene.path, true) };
        AssetDatabase.SaveAssets();
        Debug.Log($"MAP_VALIDATION_PASS nodes={atlas.locations.Length} roads={atlas.roads.Length} route={path.Count}");
        if (Environment.GetCommandLineArgs().Contains("-mapBuildPlayer"))
        {
            var result = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { scene.path }, locationPathName = "Build/MapPreview/NewEra.exe",
                target = BuildTarget.StandaloneWindows64, options = BuildOptions.Development
            });
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Player build failed: " + result.summary.result);
        }
    }
}
