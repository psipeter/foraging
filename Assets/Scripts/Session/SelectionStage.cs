using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

// The selection minigame's stage (SessionConfig.selectionStyle "minigame"): hexagonal tiles of terrain with their own fixed camera and light, built far from the world (the world is never in
// view), and a cursor the game draws itself (the mouse stays captured, which in a browser avoids releasing and re-requesting the pointer lock). The player's camera is switched off while
// the stage shows and nothing of the world is drawn; SelectionBreak fades the screen to black around the switch. A click on a bush picks it (SelectionStage.OnPick); the bushes are
// SelectionBreak's, this class only draws the stage and reads the mouse. Docs: docs/DECISIONS.md "The selection minigame".
public class SelectionStage : MonoBehaviour
{
    // Where the stage is built: far from the world's bushes and out of the player camera's view and far clip, so a replay of the player's camera never sees it.
    public static readonly Vector3 Origin = new Vector3(4000f, 1000f, 4000f);

    // True while the stage camera is the one on screen (the aim crosshair hides).
    public static bool Showing { get; private set; }

    // The ground is the main sessions' kind of terrain (scripts/tiles.py): hexagonal tiles, each a plateau at its own ground level (a moisture value: its texture and, as (1 - moisture) * terrainMaxElevation,
    // its height) with a logistic ramp of `tileRampWidth` across each edge. The grid stands on the middle tile (radius `selectionTileRadius`, flat there and the stage's height); three rings of
    // neighbours at other levels, no two adjacent alike, fill the view. Beyond them the camera's background colour shows.
    private const float CellSize = 3.5f, GroundHalf = 150f;
    private const int TileRings = 3;

    public Camera StageCamera => _camera;

    // A click picked (true) or unpicked (false) a bush: the click sound (FeedbackAudio).
    public static event Action<bool> OnClicked;

    public event Action<Tree> OnPick;
    public event Action<Tree> OnUnpick;
    public event Action OnConfirm;                 // [Enter] with every pick made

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
    private readonly MouseFilter _filter = new MouseFilter("cursor");
    private bool _picking;
    private int _target;
    private bool _commit;                           // a choice: the last pick confirms by itself
    private bool _rank;                             // a rank set: picks are numbered in order (a ring under each and its rank above the crown, selectionRankMarker), no hover halo, a pick is taken back only by clicking it
    private readonly List<Tree> _pickOrder = new List<Tree>();
    private Camera _worldCamera;                    // the choice block's camera in the real world (ShowWorld)
    private System.Func<float, float, float> _groundSampler;      // the terrain's height, while the world camera shows (the ring under a pick follows the real ground)
    private bool _fogWas;
    private Mesh _groundMesh;
    private Vector2[] _groundXZ;
    private Vector2[] _tileCenters;                 // the middle tile first, then the others by ring
    private int[] _tileRing;
    private int[][] _tileNeighbours;
    private float[] _tileMoisture;                  // each tile's moisture (SetGround)
    private float _blendScale, _maxElevation;
    private float _tileRadius;                       // the middle hexagon's circumradius: SessionConfig.selectionTileRadius, or what FitToBushes made it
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
        _tileRadius = config.SelectionTileRadius;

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
        ground.receiveShadows = true;

        var lightObject = new GameObject("StageLight");
        lightObject.transform.SetParent(transform, false);
        lightObject.transform.rotation = Quaternion.Euler(config.SelectionLightPitchRange.x, config.SelectionLightHeadingRange.x, 0f);
        _light = lightObject.AddComponent<Light>();
        _light.type = LightType.Directional;
        _light.intensity = config.SelectionLightIntensity;
        _light.color = Color.white;
        _light.shadows = LightShadows.Soft;
        _light.shadowStrength = config.SelectionShadowStrength;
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

    // The tile lattice (basis 60 degrees apart, as TileGrid): the middle tile, then each ring of neighbours out to `TileRings`; the neighbours of a tile are those a pitch away.
    private void BuildTiles()
    {
        float pitch = Mathf.Sqrt(3f) * _tileRadius;
        var a = new Vector2(pitch, 0f);
        var b = new Vector2(pitch * 0.5f, pitch * Mathf.Sqrt(3f) * 0.5f);
        var entries = new System.Collections.Generic.List<(int ring, Vector2 centre)> { (0, Vector2.zero) };
        for (int ring = 1; ring <= TileRings; ring++)
        {
            for (int i = -ring; i <= ring; i++)
            {
                for (int j = -ring; j <= ring; j++)
                {
                    if (Mathf.Max(Mathf.Abs(i), Mathf.Abs(j), Mathf.Abs(i + j)) == ring)
                    {
                        entries.Add((ring, a * i + b * j));
                    }
                }
            }
        }

        _tileCenters = new Vector2[entries.Count];
        _tileRing = new int[entries.Count];
        for (int t = 0; t < entries.Count; t++)
        {
            _tileRing[t] = entries[t].ring;
            _tileCenters[t] = entries[t].centre;
        }

        _tileNeighbours = new int[entries.Count][];
        for (int t = 0; t < entries.Count; t++)
        {
            var near = new System.Collections.Generic.List<int>();
            for (int u = 0; u < entries.Count; u++)
            {
                if (u != t && Vector2.Distance(_tileCenters[t], _tileCenters[u]) < pitch * 1.05f)
                {
                    near.Add(u);
                }
            }

            _tileNeighbours[t] = near.ToArray();
        }
    }

    // The light of one selection: `pitch` degrees down, `heading` degrees from the camera's view direction (the camera looks along +z; 90 shines to the right).
    public void SetLight(float pitch, float heading)
    {
        _light.transform.rotation = Quaternion.Euler(pitch, heading, 0f);
    }

    // Sizes the stage to a set's bushes (SessionConfig.selectionFitStage; call it before SetGround, which draws the ground on the tiles): the middle hexagon's radius is the one whose apothem holds every
    // renderer's footprint and half a ramp (the ground blends across each edge: a bush on the ramp would stand on a slope), then the camera is moved back along its view line, from the config's pitch,
    // until every corner of every renderer's bounds is inside selectionViewRect. A fine lattice (81 bushes) is wider than the 5x5 grid the fixed radius and distance were set for.
    public void FitToBushes(IReadOnlyList<Tree> trees)
    {
        var corners = new List<Vector3>();
        var footprint = new List<Vector2>();
        Bounds all = default;
        bool any = false;
        foreach (Tree tree in trees)
        {
            if (tree == null)
            {
                continue;
            }

            foreach (Renderer r in tree.GetComponentsInChildren<Renderer>())
            {
                Bounds b = r.bounds;
                if (!any)
                {
                    all = b;
                    any = true;
                }
                else
                {
                    all.Encapsulate(b);
                }

                for (int c = 0; c < 8; c++)
                {
                    Vector3 corner = b.center + Vector3.Scale(b.extents, new Vector3((c & 1) == 0 ? -1f : 1f, (c & 2) == 0 ? -1f : 1f, (c & 4) == 0 ? -1f : 1f));
                    corners.Add(corner);
                    if ((c & 2) == 0)
                    {
                        footprint.Add(new Vector2(corner.x - Origin.x, corner.z - Origin.z));
                    }
                }
            }
        }

        if (!any)
        {
            return;
        }

        float far = 0f;
        foreach (Vector2 p in footprint)
        {
            for (int k = 0; k < 3; k++)
            {
                float angle = k * 60f * Mathf.Deg2Rad;
                far = Mathf.Max(far, Mathf.Abs(p.x * Mathf.Cos(angle) + p.y * Mathf.Sin(angle)));          // the three directions the hexagon's flat sides face (BuildTiles: the tile lattice's basis)
            }
        }

        _tileRadius = Mathf.Max(_config.SelectionTileRadius, (far + _config.TileRampWidth / 2f) / (Mathf.Sqrt(3f) / 2f) + _config.SelectionHexMargin);
        BuildTiles();

        Vector4 view = _config.SelectionViewRect;
        Quaternion rotation = Quaternion.Euler(_config.SelectionCameraPitch, 0f, 0f);
        float lo = 5f, hi = 800f;
        for (int step = 0; step < 40; step++)
        {
            float distance = (lo + hi) / 2f;
            _camera.transform.SetPositionAndRotation(all.center - rotation * Vector3.forward * distance, rotation);
            bool fits = true;
            foreach (Vector3 corner in corners)
            {
                Vector3 p = _camera.WorldToViewportPoint(corner);
                if (p.z <= 0f || p.x < view.x || p.x > view.z || p.y < view.y || p.y > view.w)
                {
                    fits = false;
                    break;
                }
            }

            if (fits)
            {
                hi = distance;
            }
            else
            {
                lo = distance;
            }
        }

        _camera.transform.SetPositionAndRotation(all.center - rotation * Vector3.forward * hi, rotation);
        _camera.farClipPlane = Mathf.Max(_camera.farClipPlane, hi * 6f);
    }

    // The ground of one selection: the middle tile's level `index` (0 to tileMoistureLevels - 1, evenly spaced moistures 0 to 1) and the other tiles' drawn from `seed`, each avoiding the levels its
    // already-drawn neighbours have (so the edges show, as in tiles.py). The moisture at a vertex is the main world's: the nearest tile's and its neighbours' levels weighted by exp(-(d^2 - d_nearest^2) /
    // (2 * pitch * tau)), tau = ramp / 6 (a logistic step across each edge); it is the texture (uv2, the terrain shader blends arid, grassland and swamp by it) and the height, (middle level - moisture) *
    // terrainMaxElevation, so the middle tile is the stage's own height and drier tiles stand higher. The fallback ground (no terrain material) has one colour but the same heights.
    public void SetGround(int index, int seed)
    {
        int count = Mathf.Max(_config.TileMoistureLevels, 2);
        var level = new int[_tileCenters.Length];
        for (int t = 0; t < level.Length; t++)
        {
            level[t] = -1;
        }

        level[0] = Mathf.Clamp(index, 0, count - 1);
        var rng = new System.Random(seed);
        var order = new System.Collections.Generic.List<int>();
        for (int ring = 1; ring <= TileRings; ring++)
        {
            var inRing = new System.Collections.Generic.List<int>();
            for (int t = 0; t < level.Length; t++)
            {
                if (_tileRing[t] == ring)
                {
                    inRing.Add(t);
                }
            }

            for (int k = inRing.Count - 1; k > 0; k--)
            {
                int swap = rng.Next(k + 1);
                (inRing[k], inRing[swap]) = (inRing[swap], inRing[k]);
            }

            order.AddRange(inRing);
        }

        foreach (int t in order)
        {
            var allowed = new System.Collections.Generic.List<int>();
            for (int v = 0; v < count; v++)
            {
                bool taken = false;
                foreach (int u in _tileNeighbours[t])
                {
                    taken |= level[u] == v;
                }

                if (!taken)
                {
                    allowed.Add(v);
                }
            }

            level[t] = allowed.Count > 0 ? allowed[rng.Next(allowed.Count)] : rng.Next(count);
        }

        var moistureOf = new float[level.Length];
        for (int t = 0; t < level.Length; t++)
        {
            moistureOf[t] = level[t] / (float)(count - 1);
        }

        _tileMoisture = moistureOf;
        float pitch = Mathf.Sqrt(3f) * _tileRadius, tau = Mathf.Max(_config.TileRampWidth, 0.001f) / 6f;
        _blendScale = 2f * pitch * tau;
        _maxElevation = _config.TerrainMaxElevation;
        var vertices = new Vector3[_groundXZ.Length];
        var uv2 = new Vector2[_groundXZ.Length];
        for (int i = 0; i < vertices.Length; i++)
        {
            Vector2 p = _groundXZ[i];
            float moisture = MoistureAt(p);
            uv2[i] = new Vector2(moisture, 0f);
            vertices[i] = new Vector3(p.x, (moistureOf[0] - moisture) * _maxElevation, p.y);
        }

        _groundMesh.vertices = vertices;
        _groundMesh.uv2 = uv2;
        _groundMesh.RecalculateNormals();
        _groundMesh.RecalculateTangents();
        _groundMesh.RecalculateBounds();
    }

    // The ground's moisture at a point (stage-local x, z): the main world's weights over the tiles (see SetGround).
    private float MoistureAt(Vector2 p)
    {
        float nearest = float.MaxValue;
        for (int t = 0; t < _tileCenters.Length; t++)
        {
            nearest = Mathf.Min(nearest, (p - _tileCenters[t]).sqrMagnitude);
        }

        float sum = 0f, sumLevel = 0f;
        for (int t = 0; t < _tileCenters.Length; t++)
        {
            float w = Mathf.Exp(-((p - _tileCenters[t]).sqrMagnitude - nearest) / _blendScale);
            sum += w;
            sumLevel += w * _tileMoisture[t];
        }

        return sumLevel / sum;
    }

    // The ground's height above the stage's own (the middle tile's level) at a point (stage-local x, z): what SetGround gives the mesh there.
    private float GroundHeight(Vector2 p)
    {
        return (_tileMoisture[0] - MoistureAt(p)) * _maxElevation;
    }

    // A flat grid of cells (GroundHalf each way) in the terrain shader's inputs: uv in the world's texture scale, no mountain weights; SetGround fills the moisture and the heights.
    private Mesh GroundMesh(float worldHalfExtent)
    {
        BuildTiles();
        int n = Mathf.RoundToInt(2f * GroundHalf / CellSize) + 1;
        _groundXZ = new Vector2[n * n];
        var uv = new Vector2[n * n];
        var triangles = new int[(n - 1) * (n - 1) * 6];
        float scale = 1f / (2f * Mathf.Max(worldHalfExtent, 1f));
        for (int ix = 0; ix < n; ix++)
        {
            for (int iz = 0; iz < n; iz++)
            {
                var p = new Vector2(-GroundHalf + ix * CellSize, -GroundHalf + iz * CellSize);
                _groundXZ[ix * n + iz] = p;
                uv[ix * n + iz] = p * scale;
            }
        }

        int t = 0;
        for (int ix = 0; ix < n - 1; ix++)
        {
            for (int iz = 0; iz < n - 1; iz++)
            {
                int a = ix * n + iz, b = a + 1, c = a + n, d = c + 1;
                triangles[t++] = a; triangles[t++] = b; triangles[t++] = d;
                triangles[t++] = a; triangles[t++] = d; triangles[t++] = c;
            }
        }

        var mesh = new Mesh { name = "StageGround", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
        mesh.vertices = new Vector3[n * n];
        mesh.uv = uv;
        mesh.uv2 = new Vector2[n * n];
        mesh.uv3 = new Vector2[n * n];
        mesh.triangles = triangles;
        return mesh;
    }

    // A flat ring of unit inner radius on the ground under a picked bush (selectionMarker "ring"): solid, in selectionRingColor, scaled to the bush's canopy.
    private void SetRing(Tree tree, bool on)
    {
        if (!on)
        {
            if (_rings.TryGetValue(tree, out GameObject old))
            {
                KillRing(old);
                _rings.Remove(tree);
            }

            return;
        }

        if (_rings.ContainsKey(tree))
        {
            return;
        }

        if (_ringMaterial == null)
        {
            _ringMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            _ringMaterial.SetColor("_BaseColor", _config.SelectionRingColor);
            _ringMaterial.SetFloat("_Smoothness", 0f);
        }

        var ring = new GameObject("StageRing");
        ring.transform.SetParent(transform, false);
        bool world = _groundSampler != null;
        float baseY = world ? tree.transform.position.y : Origin.y;
        ring.transform.position = new Vector3(tree.transform.position.x, baseY, tree.transform.position.z);
        Vector2 at = world ? new Vector2(tree.transform.position.x, tree.transform.position.z) : new Vector2(tree.transform.position.x - Origin.x, tree.transform.position.z - Origin.z);
        ring.AddComponent<MeshFilter>().sharedMesh = RingMesh(tree.CanopyRadius * 1.15f, tree.CanopyRadius * 1.15f * 1.2f, at, baseY);
        MeshRenderer renderer = ring.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = _ringMaterial;
        renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        _rings[tree] = ring;
    }

    // The ring's mesh follows the ground: each vertex is at the ground's height there (the corner of the middle tile is not exactly flat, and a flat ring would go under the ground there), a little above it.
    private Mesh RingMesh(float inner, float outer, Vector2 centre, float baseY)
    {
        const int segments = 64;
        var vertices = new Vector3[2 * segments];
        var triangles = new int[6 * segments];
        for (int i = 0; i < segments; i++)
        {
            float angle = 2f * Mathf.PI * i / segments;
            var direction = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle));
            vertices[2 * i] = new Vector3(direction.x * inner, RingHeight(centre + direction * inner, baseY) + 0.08f, direction.y * inner);
            vertices[2 * i + 1] = new Vector3(direction.x * outer, RingHeight(centre + direction * outer, baseY) + 0.08f, direction.y * outer);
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

    // The ground's height at a point of the ring, from the ring's own base: the stage's tiles (stage coordinates), or the real terrain while the world camera shows (world coordinates).
    private float RingHeight(Vector2 p, float baseY)
    {
        return _groundSampler != null ? _groundSampler(p.x, p.y) - baseY : GroundHeight(p);
    }

    private static void KillRing(GameObject ring)
    {
        Kill(ring.GetComponent<MeshFilter>().sharedMesh);
        Kill(ring);
    }

    // Takes the rings away (the set's bushes are gone).
    public void ClearMarks()
    {
        _pickOrder.Clear();
        foreach (GameObject ring in _rings.Values)
        {
            KillRing(ring);
        }

        _rings.Clear();
    }

    // The rank (1 = best) of each picked bush as the white number floating above its crown (`Tree.SetRank`, seen from the stage's camera): static, it appears and renumbers at once; an unpicked bush has none.
    private void RefreshRankLabels()
    {
        if (!_config.SelectionRankMarker.Contains("number"))
        {
            return;
        }

        Transform view = _worldCamera != null && _worldCamera.enabled ? _worldCamera.transform : _camera.transform;
        foreach (Tree tree in _trees)
        {
            if (tree != null)
            {
                int index = _pickOrder.IndexOf(tree);
                tree.SetRank(index >= 0 ? index + 1 : 0, view);
            }
        }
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
            Kill(_groundMaterial);
        }

        if (_groundMesh != null)
        {
            Kill(_groundMesh);
        }

        if (_ringMaterial != null)
        {
            Kill(_ringMaterial);
        }

        if (_cursorTexture != null)
        {
            Kill(_cursorTexture);
        }

        if (_black != null)
        {
            Kill(_black.gameObject);
        }

        if (_cursor != null)
        {
            Kill(_cursor.gameObject);
        }
    }

    // Destroy in play, DestroyImmediate in the Editor's edit mode (the stage preview used to look at it).
    private static void Kill(UnityEngine.Object o)
    {
        if (Application.isPlaying)
        {
            Destroy(o);
        }
        else
        {
            DestroyImmediate(o);
        }
    }

    // The choice block's view (docs/PAIR_PICKER_PLAN.md, section 7): a copy of the player's camera standing at `position` in the real world, looking along `yaw` and `pitch`, draws the real terrain, the sky and the mountains
    // with the sun as it is set (SunController.NoonHeld); the world's own bushes are left out (their layer is not in its culling mask) and the choice's two stand on the real ground. The player is not moved and its camera
    // is only switched off, as for the stage. `ground` gives the terrain's height at (x, z) for the ring under a picked bush. Call it under the black cover; `Show(false)` ends it.
    public void ShowWorld(bool on, Vector3 position, float yaw, float pitch, float fov, System.Func<float, float, float> ground)
    {
        if (!on)
        {
            if (_worldCamera != null)
            {
                _worldCamera.enabled = false;
            }

            _groundSampler = null;
            return;
        }

        if (_worldCamera == null)
        {
            var cameraObject = new GameObject("ChoiceWorldCamera");
            cameraObject.transform.SetParent(transform, false);
            _worldCamera = cameraObject.AddComponent<Camera>();
            _worldCamera.CopyFrom(_main);
            _worldCamera.cullingMask = (_main.cullingMask & ~(1 << LayerMask.NameToLayer("Tree"))) | (1 << SelectionBreak.StageLayer);
            _worldCamera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }

        _worldCamera.fieldOfView = fov;
        _worldCamera.transform.SetPositionAndRotation(position, Quaternion.Euler(pitch, yaw, 0f));
        _camera.enabled = false;
        _light.enabled = false;
        RenderSettings.fog = _fogWas;                         // the world's own fog setting (the stage switched it off)
        _worldCamera.enabled = true;
        if (_main != null)
        {
            _main.enabled = false;
        }

        Showing = true;
        _groundSampler = ground;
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
        if (!on && _worldCamera != null)
        {
            _worldCamera.enabled = false;
            _groundSampler = null;
        }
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

    // [Space] or a click on the bush under the cursor (moved by the mouse or the arrow keys) picks it (up to `target`) or, on a picked one, unpicks it, and [Enter] confirms once `target` are picked, until EndPicking.
    // `commitOnPick` (a choice): the pick that makes `target` ends the set at once (OnConfirm follows OnPick), and a pick is not taken back.
    public void BeginPicking(IEnumerable<Tree> trees, int target, bool commitOnPick = false, bool rank = false)
    {
        _target = target;
        _commit = commitOnPick;
        _rank = rank;
        _pickOrder.Clear();
        ClearMarks();
        _trees.Clear();
        _trees.AddRange(trees);
        _picked.Clear();
        _hover = null;
        _position = new Vector2(Screen.width * 0.5f, Screen.height * (commitOnPick || rank ? 0.36f : 0.5f));          // a choice's cursor starts between the two bushes at the height of their bodies (a squat bush lies low on the screen), the grid's in the middle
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
        if (!_picking || Time.timeScale <= 0f || PointerLockGuard.InputBlocked || mouse == null)
        {
            return;
        }

        _position += _filter.Apply(_config, mouse.delta.ReadValue(), Time.deltaTime) * (_config.SelectionCursorSpeed * LookSpeed.Multiplier) + ArrowKeys.Axis * (_config.SelectionCursorKeySpeed * Time.deltaTime);       // the mouse and the arrow keys both move the cursor
        _position.x = Mathf.Clamp(_position.x, 0f, Screen.width);
        _position.y = Mathf.Clamp(_position.y, 0f, Screen.height);
        PlaceCursor();

        Ray ray = (_worldCamera != null && _worldCamera.enabled ? _worldCamera : _camera).ScreenPointToRay(_position);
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

        Keyboard keyboard = Keyboard.current;
        if (_hover != null && ((keyboard != null && keyboard.spaceKey.wasPressedThisFrame) || mouse.leftButton.wasPressedThisFrame))       // [Space] or a click picks or unpicks the bush under the cursor, whether the mouse or the arrow keys put it there
        {
            Tree clicked = _hover;
            if (!_commit && _picked.Remove(clicked))
            {
                _pickOrder.Remove(clicked);
                SetRing(clicked, false);
                if (_rank)
                {
                    RefreshRankLabels();
                }

                OnClicked?.Invoke(false);
                OnUnpick?.Invoke(clicked);
            }
            else if (_picked.Count < _target)
            {
                _picked.Add(clicked);
                _pickOrder.Add(clicked);
                if (_rank)
                {
                    if (_config.SelectionRankMarker.Contains("ring"))
                    {
                        SetRing(clicked, true);
                    }

                    RefreshRankLabels();
                }
                else if (_config.SelectionMarker == "ring")
                {
                    SetRing(clicked, true);
                }

                OnClicked?.Invoke(true);
                OnPick?.Invoke(clicked);
                if (_commit && _picked.Count == _target)
                {
                    OnConfirm?.Invoke();
                }
            }
        }

        if (_picked.Count == _target && keyboard != null && (keyboard.enterKey.wasPressedThisFrame || keyboard.numpadEnterKey.wasPressedThisFrame))
        {
            OnConfirm?.Invoke();
        }

        foreach (Tree tree in _trees)
        {
            if (tree == null)
            {
                continue;
            }

            if (_rank)
            {
                tree.SetHighlight(0f, false, true);                 // no hover halo and no highlight on a pick: the ring and the number mark it
            }
            else if (_picked.Contains(tree) && _config.SelectionMarker != "ring")
            {
                tree.SetHighlight(1f, true, true);
            }
            else
            {
                tree.SetHighlight(tree == _hover ? 0.7f : 0f, false, true);
            }
        }
    }

    // The ray against the bush's visible canopy: the upper half of its ellipsoid (the lower half is under the ground). The first hit counts only if it is above the ground, so a ray that
    // reaches the canopy through the ground, beside the visible part, misses; selectionPickScale 1 is the canopy exactly. The distance of the hit orders overlapping bushes, nearest first.
    private bool Hit(Tree tree, Ray ray, out float distance)
    {
        distance = 0f;
        Vector3 radii = tree.CanopyHalfExtents * _config.SelectionPickScale;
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
        return distance > 0f && ray.GetPoint(distance).y >= tree.transform.position.y;
    }
}
