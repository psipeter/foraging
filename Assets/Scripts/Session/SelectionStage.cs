using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

// The selection minigame's stage (SessionConfig.selectionStyle "minigame"): a flat green ground with its own fixed camera and light, built far from the world (the world is never in
// view), and a cursor the game draws itself (the mouse stays captured, which in a browser avoids releasing and re-requesting the pointer lock). The player's camera is switched off while
// the stage shows and nothing of the world is drawn; SelectionBreak fades the screen to black around the switch. A click on a bush picks it (SelectionStage.OnPick); the bushes are
// SelectionBreak's, this class only draws the stage and reads the mouse. Docs: docs/DECISIONS.md "The selection minigame".
public class SelectionStage : MonoBehaviour
{
    // Where the stage is built: far from the world's bushes and out of the player camera's view and far clip, so a replay of the player's camera never sees it.
    public static readonly Vector3 Origin = new Vector3(4000f, 1000f, 4000f);

    // True while the stage camera is the one on screen (the aim crosshair hides).
    public static bool Showing { get; private set; }

    private const float GroundSize = 600f;           // wider than the camera sees at a pitch of 25 degrees or more

    // A click picked (true) or unpicked (false) a bush: the click sound (FeedbackAudio).
    public static event Action<bool> OnClicked;

    public event Action<Tree> OnPick;
    public event Action<Tree> OnUnpick;
    public event Action OnConfirm;                 // [Space] with every pick made

    private SessionConfig _config;
    private Camera _main;
    private Camera _camera;
    private Light _light;
    private GameObject _ground;
    private Material _groundMaterial;
    private Canvas _canvas;
    private Image _black;
    private Image _cursor;
    private Texture2D _cursorTexture;
    private float _blackAlpha;

    private readonly List<Tree> _trees = new List<Tree>();
    private readonly HashSet<Tree> _picked = new HashSet<Tree>();
    private Tree _hover;
    private Vector2 _position;
    private bool _picking;
    private int _target;
    private bool _fogWas;
    private Mesh _groundMesh;
    private Mesh _ringMesh;
    private Material _ringMaterial;
    private readonly Dictionary<Tree, GameObject> _rings = new Dictionary<Tree, GameObject>();

    public static SelectionStage Create(SessionConfig config, Camera main, Canvas canvas, Material terrain)
    {
        var go = new GameObject("SelectionStage");
        SelectionStage stage = go.AddComponent<SelectionStage>();
        stage.Build(config, main, canvas, terrain);
        return stage;
    }

    private void Build(SessionConfig config, Camera main, Canvas canvas, Material terrain)
    {
        _config = config;
        _main = main;
        _canvas = canvas;

        _ground = new GameObject("StageGround");
        _ground.transform.SetParent(transform, false);
        _ground.transform.position = Origin;
        Renderer ground = _ground.AddComponent<MeshRenderer>();
        if (terrain != null)
        {
            // The terrain's own shader and grassland texture (moisture 0.5), at the world's texture scale, lit by the stage's light.
            _groundMaterial = new Material(terrain);
            _groundMaterial.SetFloat("_GrayAmount", 0f);
            _groundMesh = GroundMesh(config.WorldHalfExtent);
            _ground.AddComponent<MeshFilter>().sharedMesh = _groundMesh;
        }
        else
        {
            _groundMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            _groundMaterial.SetColor("_BaseColor", config.SelectionGroundColor);
            _groundMaterial.SetFloat("_Smoothness", 0f);
            _groundMesh = GroundMesh(config.WorldHalfExtent);
            _ground.AddComponent<MeshFilter>().sharedMesh = _groundMesh;
        }

        ground.sharedMaterial = _groundMaterial;
        ground.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        ground.receiveShadows = false;

        var lightObject = new GameObject("StageLight");
        lightObject.transform.SetParent(transform, false);
        lightObject.transform.rotation = Quaternion.Euler(55f, 25f, 0f);
        _light = lightObject.AddComponent<Light>();
        _light.type = LightType.Directional;
        _light.intensity = config.SelectionLightIntensity;
        _light.color = Color.white;
        _light.shadows = LightShadows.None;
        _light.enabled = false;

        var cameraObject = new GameObject("StageCamera");
        cameraObject.transform.SetParent(transform, false);
        _camera = cameraObject.AddComponent<Camera>();
        _camera.clearFlags = CameraClearFlags.SolidColor;
        _camera.backgroundColor = config.SelectionGroundColor * 0.6f;
        _camera.fieldOfView = config.SelectionCameraFov;
        _camera.nearClipPlane = 0.3f;
        _camera.farClipPlane = config.SelectionCameraDistance * 4f;
        Quaternion rotation = Quaternion.Euler(config.SelectionCameraPitch, 0f, 0f);
        Vector3 target = Origin + Vector3.up * 1.5f + Vector3.back * config.SelectionCameraShift;
        cameraObject.transform.SetPositionAndRotation(target - rotation * Vector3.forward * config.SelectionCameraDistance, rotation);
        _camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        _camera.enabled = false;

        var black = new GameObject("StageBlack", typeof(RectTransform), typeof(Image));
        black.transform.SetParent(canvas.transform, false);
        _black = black.GetComponent<Image>();
        _black.color = new Color(0f, 0f, 0f, 0f);
        _black.raycastTarget = false;
        var rect = black.GetComponent<RectTransform>();
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.offsetMin = Vector2.zero;
        rect.offsetMax = Vector2.zero;
        black.SetActive(false);

        _cursorTexture = CursorTexture();
        var cursor = new GameObject("StageCursor", typeof(RectTransform), typeof(Image));
        cursor.transform.SetParent(canvas.transform, false);
        _cursor = cursor.GetComponent<Image>();
        _cursor.sprite = Sprite.Create(_cursorTexture, new Rect(0, 0, _cursorTexture.width, _cursorTexture.height), new Vector2(0.5f, 0.5f), 100f);
        _cursor.raycastTarget = false;
        var cursorRect = cursor.GetComponent<RectTransform>();
        cursorRect.anchorMin = Vector2.zero;
        cursorRect.anchorMax = Vector2.zero;
        cursorRect.pivot = new Vector2(0.5f, 0.5f);
        cursorRect.sizeDelta = new Vector2(_cursorTexture.width, _cursorTexture.height);
        cursor.SetActive(false);
    }

    // The ground's texture: 0 arid, 1 grassland, 2 swamp (the terrain shader's moisture 0, 0.5, 1). The fallback ground (no terrain material) has one colour.
    public void SetGround(int index)
    {
        float moisture = Mathf.Clamp(index, 0, 2) * 0.5f;
        _groundMesh.uv2 = new[] { new Vector2(moisture, 0f), new Vector2(moisture, 0f), new Vector2(moisture, 0f), new Vector2(moisture, 0f) };
    }

    // A flat square (GroundSize across) in the terrain shader's inputs: uv in the world's texture scale, moisture 0.5 (grassland), no mountain weights.
    private static Mesh GroundMesh(float worldHalfExtent)
    {
        const float h = GroundSize / 2f;
        var mesh = new Mesh { name = "StageGround" };
        mesh.vertices = new[] { new Vector3(-h, 0f, -h), new Vector3(-h, 0f, h), new Vector3(h, 0f, h), new Vector3(h, 0f, -h) };
        float scale = 1f / (2f * Mathf.Max(worldHalfExtent, 1f));
        mesh.uv = new[] { new Vector2(-h, -h) * scale, new Vector2(-h, h) * scale, new Vector2(h, h) * scale, new Vector2(h, -h) * scale };
        mesh.uv2 = new[] { new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0.5f, 0f) };
        mesh.uv3 = new Vector2[4];
        mesh.triangles = new[] { 0, 1, 2, 0, 2, 3 };
        mesh.RecalculateNormals();
        mesh.RecalculateTangents();
        mesh.RecalculateBounds();
        return mesh;
    }

    // A flat ring of unit inner radius on the ground under a picked bush (selectionMarker "ring"): solid, in selectionRingColor, scaled to the bush's canopy.
    private void SetRing(Tree tree, bool on)
    {
        if (!on)
        {
            if (_rings.TryGetValue(tree, out GameObject old))
            {
                Destroy(old);
                _rings.Remove(tree);
            }

            return;
        }

        if (_rings.ContainsKey(tree))
        {
            return;
        }

        if (_ringMesh == null)
        {
            _ringMesh = RingMesh(1f, 1.2f);
            _ringMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            _ringMaterial.SetColor("_BaseColor", _config.SelectionRingColor);
            _ringMaterial.SetFloat("_Smoothness", 0f);
        }

        var ring = new GameObject("StageRing");
        ring.transform.SetParent(transform, false);
        ring.transform.position = new Vector3(tree.transform.position.x, Origin.y + 0.05f, tree.transform.position.z);
        ring.transform.localScale = Vector3.one * (tree.CanopyRadius * 1.15f);
        ring.AddComponent<MeshFilter>().sharedMesh = _ringMesh;
        MeshRenderer renderer = ring.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = _ringMaterial;
        renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        _rings[tree] = ring;
    }

    private static Mesh RingMesh(float inner, float outer)
    {
        const int segments = 64;
        var vertices = new Vector3[2 * segments];
        var triangles = new int[6 * segments];
        for (int i = 0; i < segments; i++)
        {
            float angle = 2f * Mathf.PI * i / segments;
            Vector3 direction = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle));
            vertices[2 * i] = direction * inner;
            vertices[2 * i + 1] = direction * outer;
            int a = 2 * i, b = 2 * i + 1, c = (2 * i + 2) % (2 * segments), d = (2 * i + 3) % (2 * segments);
            triangles[6 * i] = a;
            triangles[6 * i + 1] = c;
            triangles[6 * i + 2] = b;
            triangles[6 * i + 3] = b;
            triangles[6 * i + 4] = c;
            triangles[6 * i + 5] = d;
        }

        var mesh = new Mesh { name = "StageRing", vertices = vertices, triangles = triangles };
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        return mesh;
    }

    // Takes the rings away (the set's bushes are gone).
    public void ClearMarks()
    {
        foreach (GameObject ring in _rings.Values)
        {
            Destroy(ring);
        }

        _rings.Clear();
    }

    // A ring with a dark outline and a centre dot: readable on the green ground and on a bush.
    private static Texture2D CursorTexture()
    {
        const int size = 48;
        var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
        Vector2 c = new Vector2((size - 1) / 2f, (size - 1) / 2f);
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float d = Vector2.Distance(new Vector2(x, y), c);
                float ring = Mathf.Clamp01(1.5f - Mathf.Abs(d - 13f));                    // white, 3 px wide
                float outline = Mathf.Clamp01(1.5f - Mathf.Abs(d - 13f) + 1.5f) * (1f - ring);
                float dot = Mathf.Clamp01(3f - d);
                float white = Mathf.Max(ring, dot);
                float alpha = Mathf.Max(white, outline * 0.8f);
                texture.SetPixel(x, y, new Color(white, white, white, alpha));
            }
        }

        texture.Apply();
        return texture;
    }

    private void OnDestroy()
    {
        if (Showing)
        {
            Show(false);
        }

        if (_groundMaterial != null)
        {
            Destroy(_groundMaterial);
        }

        if (_ringMaterial != null)
        {
            Destroy(_ringMaterial);
        }

        if (_cursorTexture != null)
        {
            Destroy(_cursorTexture);
        }

        if (_black != null)
        {
            Destroy(_black.gameObject);
        }

        if (_cursor != null)
        {
            Destroy(_cursor.gameObject);
        }
    }

    // The stage camera and light on or off; the player's camera is the other way round. The caller holds the sun's lighting (SunController.SetStageLighting) and fades around the switch.
    public void Show(bool on)
    {
        if (on && !Showing)
        {
            _fogWas = RenderSettings.fog;
            RenderSettings.fog = false;                // the world's fog would wash the ground out at the camera's distance
        }
        else if (!on && Showing)
        {
            RenderSettings.fog = _fogWas;
        }

        Showing = on;
        if (_main != null)
        {
            _main.enabled = !on;
        }

        _camera.enabled = on;
        _light.enabled = on;
    }

    // Fades the black cover in (1) or out (0) over `seconds` (real time).
    public IEnumerator FadeBlack(float target, float seconds)
    {
        float from = _blackAlpha;
        _black.gameObject.SetActive(true);
        _black.transform.SetAsLastSibling();
        float elapsed = 0f;
        while (elapsed < seconds)
        {
            elapsed += Time.unscaledDeltaTime;
            _blackAlpha = Mathf.Lerp(from, target, Mathf.Clamp01(elapsed / Mathf.Max(seconds, 0.0001f)));
            _black.color = new Color(0f, 0f, 0f, _blackAlpha);
            yield return null;
        }

        _blackAlpha = target;
        _black.color = new Color(0f, 0f, 0f, target);
        _black.gameObject.SetActive(target > 0f);
    }

    // Clicks on these bushes pick them (up to `target`) or, on a picked one, unpick it, and [Space] confirms once `target` are picked, until EndPicking.
    public void BeginPicking(IEnumerable<Tree> trees, int target)
    {
        _target = target;
        ClearMarks();
        _trees.Clear();
        _trees.AddRange(trees);
        _picked.Clear();
        _hover = null;
        _position = new Vector2(Screen.width, Screen.height) * 0.5f;
        _picking = true;
        _cursor.gameObject.SetActive(true);
        _cursor.transform.SetAsLastSibling();
        PlaceCursor();
    }

    // No more clicks and no cursor; the picked bushes keep their marks until the caller destroys them.
    public void EndPicking()
    {
        _picking = false;
        _cursor.gameObject.SetActive(false);
    }

    private void PlaceCursor()
    {
        _cursor.rectTransform.anchoredPosition = _position / _canvas.scaleFactor;
    }

    private void Update()
    {
        Mouse mouse = Mouse.current;
        if (!_picking || Time.timeScale <= 0f || PointerLockGuard.MouseFree || mouse == null)
        {
            return;
        }

        _position += mouse.delta.ReadValue() * _config.SelectionCursorSpeed;
        _position.x = Mathf.Clamp(_position.x, 0f, Screen.width);
        _position.y = Mathf.Clamp(_position.y, 0f, Screen.height);
        PlaceCursor();

        Ray ray = _camera.ScreenPointToRay(_position);
        _hover = null;
        float nearest = float.MaxValue;
        foreach (Tree tree in _trees)
        {
            if (tree != null && Hit(tree, ray, out float distance) && distance < nearest)
            {
                nearest = distance;
                _hover = tree;
            }
        }

        if (_hover != null && mouse.leftButton.wasPressedThisFrame)
        {
            Tree clicked = _hover;
            if (_picked.Remove(clicked))
            {
                SetRing(clicked, false);
                OnClicked?.Invoke(false);
                OnUnpick?.Invoke(clicked);
            }
            else if (_picked.Count < _target)
            {
                _picked.Add(clicked);
                if (_config.SelectionMarker == "ring")
                {
                    SetRing(clicked, true);
                }

                OnClicked?.Invoke(true);
                OnPick?.Invoke(clicked);
            }
        }

        if (_picked.Count == _target && Keyboard.current != null && Keyboard.current.spaceKey.wasPressedThisFrame)
        {
            OnConfirm?.Invoke();
        }

        foreach (Tree tree in _trees)
        {
            if (tree == null)
            {
                continue;
            }

            if (_picked.Contains(tree) && _config.SelectionMarker != "ring")
            {
                tree.SetHighlight(1f, true, true);
            }
            else
            {
                tree.SetHighlight(tree == _hover ? 0.7f : 0f, false, true);
            }
        }
    }

    // The ray against the bush's canopy (an ellipsoid about the bush's up axis, enlarged by selectionPickScale): the distance of the first hit.
    private bool Hit(Tree tree, Ray ray, out float distance)
    {
        distance = 0f;
        float scale = _config.SelectionPickScale;
        Vector3 radii = new Vector3(tree.CanopyRadius * scale, tree.CanopyHalfHeight * scale, tree.CanopyRadius * scale);
        Vector3 o = ray.origin - tree.GetWorldCenter();
        o = new Vector3(o.x / radii.x, o.y / radii.y, o.z / radii.z);
        Vector3 d = new Vector3(ray.direction.x / radii.x, ray.direction.y / radii.y, ray.direction.z / radii.z);
        float a = Vector3.Dot(d, d);
        float b = Vector3.Dot(o, d);
        float discriminant = b * b - a * (Vector3.Dot(o, o) - 1f);
        if (discriminant < 0f)
        {
            return false;
        }

        distance = (-b - Mathf.Sqrt(discriminant)) / a;
        return distance > 0f;
    }
}
