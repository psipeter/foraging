using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

/*
Tree Prefab Setup (local space under this `Tree` object):

Canopy:
  - Sphere GameObject (mesh replaced at runtime with Unity default sphere)
  - Code sets: position (0, 0, 0), local rotation identity
  - No colliders on prefab children; harvest availability comes from HarvestManager (distance + bearing)
  - MeshRenderer material instance; the highlight is a fresnel rim overlay (CanopyRim shader) set each frame by
    HarvestManager: soft glow while approaching, plus a crisp edge line on the selected bush

Fruits:
  - Fruits are fully runtime-generated in `ApplyAttributes()` (no fruit children required in the prefab).
  - No colliders on fruits; Tree removes the default primitive collider as part of generation.
*/
public class Tree : MonoBehaviour
{
    public TreeAttributes attributes;
    public int treeId;
    public SessionConfig sessionConfig;
    public Material rimMaterial;
    public float groundYOverride = float.NaN;          // a bush of a selection stage stands on its disc, not on the terrain: the ground height there

    [SerializeField] private TerrainManager terrainManager;

    [SerializeField] private GameObject canopy;

    [SerializeField] public int fruitCount = 10;
    [SerializeField] public float fruitRadius = 0.15f;
    [SerializeField] public int fruitSeed;
    // Reward of the k-th fruit taken from this bush (from the world file); null falls back to a fresh draw.
    public int[] fruitRewards;

    private MeshRenderer _canopyRenderer;
    private Material _canopyMaterial;

    private float _highlightLevel;
    private bool _highlightSelected;
    private bool _highlightEmphasis;
    private const float RimScale = 1.03f;
    private GameObject _rimObject;
    private Material _rimInstance;
    private float _softCurrent;
    private float _crispCurrent;
    private bool _rimActive;
    private float _selectedBlend;
    private bool _spent;
    private Color _canopyBaseColor = Color.white;
    private Color _canopyNeutralColor = Color.white;
    private Color _canopyCurrent = Color.white;          // the tint the canopy has now (before any grey), whatever last set it
    private Texture _canopyTexture;
    private int _grayLevel;
    private MaterialPropertyBlock _grayBlock;
    private Renderer[] _fruitRenderers;
    private TextMeshPro _rankLabel;
    private Transform _rankCamera;
    private bool[] _collected;
    private float _labelFullSizeDistance;                // the number above the crown keeps its on-screen size up to this distance and shrinks beyond it (0: always the same on screen; the selection's ranks)
    private bool _aidShowing;                            // the memory aid takes this bush's spent look over (ShowMemoryAid)
    private float _aidCanopyGray, _aidFruitGray;        // the memory aid's grey, kept when a selection break fades the bush to grey and back (SetGray)
    private Vector3 _fruitLocalScale = Vector3.one;      // the fruit's scale on the canopy (the pop shrinks it to nothing; the memory aid puts it back)
    public static event System.Action<Tree> OnSpent;     // a bush turned spent (all its fruit taken, also when a resume restores it): MemoryAid

    private List<GameObject> _fruits = new List<GameObject>();

    private static readonly Color ColorLow = new Color(0.2f, 0.4f, 1.0f);
    private static readonly Color ColorHigh = new Color(1.0f, 0.5f, 0.1f);

    private static Mesh _sphereMesh;

    public bool isHarvested = false;

    public int FruitCount => _fruits.Count;
    public float CanopyRadius { get; private set; }
    // Half the canopy's height: the vertical radius of its ellipsoid, which is centred on the ground at the bush (the lower half is buried).
    // The canopy's half extents (x, y, z) in the world: the visible bush is the upper half of this ellipsoid about the canopy's centre (a half-buried sphere).
    public Vector3 CanopyHalfExtents => canopy != null ? canopy.transform.lossyScale * 0.5f : new Vector3(CanopyRadius, CanopyRadius, CanopyRadius);
    public float CanopyHalfHeight => canopy != null ? canopy.transform.lossyScale.y * 0.5f : CanopyRadius;

    // Seconds already spent on the fruit currently being picked; kept here so a bush left mid-fruit resumes
    // where it was (and the progress ring does not jump back up).
    public float PartialProgress { get; set; }

    public int FruitsRemaining
    {
        get
        {
            int remaining = 0;
            for (int i = 0; i < _fruits.Count; i++)
            {
                if (_collected == null || !_collected[i])
                {
                    remaining++;
                }
            }

            return remaining;
        }
    }

    // Destroy is an error outside play mode, where the Editor's session preview (Foraging > Session preview) builds bushes: DestroyImmediate is the edit-mode form.
    private static void Discard(UnityEngine.Object target)
    {
        if (Application.isPlaying)
        {
            Destroy(target);
        }
        else
        {
            DestroyImmediate(target);
        }
    }

    private void Awake()
    {
        gameObject.tag = "Interactable";

        if (canopy != null)
        {
            _canopyRenderer = canopy.GetComponent<MeshRenderer>();
            if (_canopyRenderer != null)
            {
                _canopyMaterial = new Material(_canopyRenderer.sharedMaterial);
                _canopyRenderer.material = _canopyMaterial;
                if (_canopyMaterial.HasProperty("_BaseColor"))
                {
                    _canopyBaseColor = _canopyMaterial.GetColor("_BaseColor");
                    _canopyNeutralColor = _canopyBaseColor;
                    _canopyCurrent = _canopyBaseColor;
                }
            }
        }
    }

    private void Update()
    {
        if (_rimInstance != null && sessionConfig != null)
        {
            UpdateRim();
        }
    }

    // Soft edge glow scaled by the glow level; a thin crisp edge line only on the selected bush.
    // Both ease toward their targets so the cues fade in and out instead of popping.
    private void UpdateRim()
    {
        float softTarget = _highlightLevel * sessionConfig.RimApproachIntensity * (_highlightEmphasis ? sessionConfig.SelectionRimBoost * 0.5f : 1f);
        float boost = _highlightEmphasis ? sessionConfig.SelectionRimBoost : 1f;
        float crispTarget = _highlightSelected ? sessionConfig.RimSelectedIntensity * boost : 0f;
        float ease = 1f - Mathf.Exp(-12f * Time.deltaTime);
        _softCurrent = Mathf.Lerp(_softCurrent, softTarget, ease);
        _crispCurrent = Mathf.Lerp(_crispCurrent, crispTarget, ease);

        bool visible = _softCurrent > 0.002f || _crispCurrent > 0.002f;
        if (visible != _rimActive)
        {
            _rimActive = visible;
            _rimObject.SetActive(visible);
        }

        if (!visible)
        {
            return;
        }

        // Slightly different rim color once the bush is selected (harvestable).
        _selectedBlend = Mathf.Lerp(_selectedBlend, _highlightSelected ? 1f : 0f, ease);
        _rimInstance.SetColor("_RimColor", Color.Lerp(sessionConfig.RimColor, sessionConfig.RimSelectedColor, _selectedBlend));
        _rimObject.transform.localScale = Vector3.one * Mathf.Lerp(RimScale, _highlightEmphasis ? sessionConfig.SelectionRimScale : RimScale, _selectedBlend);
        _rimInstance.SetFloat("_SoftIntensity", _softCurrent);
        _rimInstance.SetFloat("_SoftPower", sessionConfig.RimApproachPower);
        _rimInstance.SetFloat("_CrispIntensity", _crispCurrent);
        _rimInstance.SetFloat("_CrispPower", sessionConfig.RimSelectedPower);
    }

    public void ApplyAttributes()
    {
        if (canopy == null)
        {
            return;
        }

        // Decorative canopy tint, drawn from the bush's own seed (independent of the fruit layout's draws and of every attribute).
        if (sessionConfig != null && _canopyMaterial != null && _canopyMaterial.HasProperty("_BaseColor"))
        {
            float tintPosition = (float)new System.Random(fruitSeed ^ 0x1bd1e995).NextDouble();
            _canopyBaseColor = _canopyNeutralColor * sessionConfig.CanopyTint(tintPosition);
            _canopyCurrent = _canopyBaseColor;
            _canopyMaterial.SetColor("_BaseColor", _canopyBaseColor);
        }

        Vector2 shapeRange = sessionConfig != null ? sessionConfig.ShapeRange : new Vector2(0f, 1f);
        float shapeT = Mathf.InverseLerp(shapeRange.x, shapeRange.y, attributes.shape);

        Vector2 widthRange = sessionConfig != null ? sessionConfig.CanopyWidthRange : new Vector2(1.0f, 2.5f);
        Vector2 heightRange = sessionConfig != null ? sessionConfig.CanopyHeightRange : new Vector2(0.6f, 1.4f);

        // Bush silhouette: squat/wide (shape=0) to tall/narrow (shape=1).
        float sx = Mathf.Lerp(widthRange.y, widthRange.x, shapeT);
        float sy = Mathf.Lerp(heightRange.x, heightRange.y, shapeT);
        float sz = Mathf.Lerp(widthRange.y, widthRange.x, shapeT);

        canopy.transform.localScale = new Vector3(sx, sy, sz);
        canopy.transform.localPosition = new Vector3(0f, 0f, 0f);

        Vector3 canopyScale = canopy.transform.localScale;

        canopy.transform.localRotation = Quaternion.identity;

        MeshFilter meshFilter = canopy.GetComponent<MeshFilter>();
        if (meshFilter == null)
        {
            meshFilter = canopy.AddComponent<MeshFilter>();
        }

        if (_sphereMesh == null)
        {
            GameObject primitive = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            _sphereMesh = primitive.GetComponent<MeshFilter>().sharedMesh;
            Discard(primitive);
        }

        meshFilter.sharedMesh = _sphereMesh;
        BuildRimOverlay();

        float maxScaleXZ = Mathf.Max(canopyScale.x, canopyScale.z);
        CanopyRadius = maxScaleXZ * 0.5f;

        // Ensure no collider remains on the canopy child, and no proximity trigger on the root
        // (harvest availability comes from HarvestManager's distance + bearing test).
        SphereCollider canopyCollider = canopy.GetComponent<SphereCollider>();
        if (canopyCollider != null)
        {
            Discard(canopyCollider);
        }

        SphereCollider rootCollider = GetComponent<SphereCollider>();
        if (rootCollider != null)
        {
            Discard(rootCollider);
        }

        // Add a capsule collider for physical blocking.
        CapsuleCollider cap = GetComponent<CapsuleCollider>();
        if (cap == null)
        {
            cap = gameObject.AddComponent<CapsuleCollider>();
        }
        cap.isTrigger = false;
        cap.direction = 1; // Y axis
        cap.center = new Vector3(0f, 0f, 0f);
        cap.radius = maxScaleXZ * 0.5f;
        cap.height = canopyScale.y;

        // Rebuild fruits procedurally.
        // Destroy existing runtime fruits first.
        for (int i = 0; i < _fruits.Count; i++)
        {
            if (_fruits[i] != null)
            {
                Discard(_fruits[i]);
            }
        }
        _fruits.Clear();

        int count = Mathf.Max(0, fruitCount);
        _collected = new bool[count];
        if (count == 0)
        {
            return;
        }

        // Fruit scale compensation: keep fruits as configurable world-space spheres.
        float radius = sessionConfig != null ? sessionConfig.FruitRadius : fruitRadius;
        Vector3 compensatedScale = new Vector3(
            radius / Mathf.Max(canopyScale.x, 0.0001f),
            radius / Mathf.Max(canopyScale.y, 0.0001f),
            radius / Mathf.Max(canopyScale.z, 0.0001f));

        _fruitLocalScale = compensatedScale;

        // Deterministic distribution per tree.
        Color fruitColor = sessionConfig != null ? sessionConfig.FruitColor(attributes.color) : Color.Lerp(ColorLow, ColorHigh, attributes.color);
        System.Random rng = new System.Random(fruitSeed);
        float goldenAngle = Mathf.PI * (3f - Mathf.Sqrt(5f));

        const int maxFibonacciAttempts = 5000;
        int placed = 0;
        int attempt = 0;
        while (placed < count && attempt < maxFibonacciAttempts)
        {
            float t = (attempt + 0.5f) / Mathf.Max(count, attempt + 1);
            t = Mathf.Clamp01(t);
            float theta = Mathf.Acos(1f - t);
            theta = Mathf.Min(theta, Mathf.PI * 0.5f);

            float phi = goldenAngle * attempt;
            phi += (float)(rng.NextDouble() * 0.3f);

            float x = Mathf.Sin(theta) * Mathf.Cos(phi) * 0.5f;
            float y = Mathf.Cos(theta) * 0.5f;
            float z = Mathf.Sin(theta) * Mathf.Sin(phi) * 0.5f;

            Vector3 worldFruitPos = canopy.transform.TransformPoint(new Vector3(x, y, z));
            float terrainY = !float.IsNaN(groundYOverride)
                ? groundYOverride
                : (terrainManager != null ? terrainManager.SampleElevation(worldFruitPos.x, worldFruitPos.z) : 0f);

            if (worldFruitPos.y <= terrainY)
            {
                attempt++;
                continue;
            }

            GameObject fruit = new GameObject();
            MeshFilter mf = fruit.AddComponent<MeshFilter>();
            mf.sharedMesh = _sphereMesh;
            fruit.AddComponent<MeshRenderer>();
            fruit.name = $"Fruit_{placed}";
            fruit.transform.SetParent(canopy.transform, false);
            fruit.transform.localScale = compensatedScale;
            fruit.transform.localPosition = new Vector3(x, y, z);

            MeshRenderer renderer = fruit.GetComponent<MeshRenderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = FruitMaterialManager.GetMaterial(fruitColor);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;      // ~2000 tiny casters per world for shadows too small to see; fruits still receive them
            }

            _fruits.Add(fruit);
            placed++;
            attempt++;
        }

        while (placed < count)
        {
            Vector3 apexLocal = new Vector3(0f, 0.5f, 0f);

            GameObject fruit = new GameObject();
            MeshFilter mf = fruit.AddComponent<MeshFilter>();
            mf.sharedMesh = _sphereMesh;
            fruit.AddComponent<MeshRenderer>();
            fruit.name = $"Fruit_{placed}";
            fruit.transform.SetParent(canopy.transform, false);
            fruit.transform.localScale = compensatedScale;
            fruit.transform.localPosition = apexLocal;

            MeshRenderer renderer = fruit.GetComponent<MeshRenderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = FruitMaterialManager.GetMaterial(fruitColor);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;      // ~2000 tiny casters per world for shadows too small to see; fruits still receive them
            }

            _fruits.Add(fruit);
            placed++;
        }
    }

    // A slightly enlarged copy of the canopy sphere with the additive fresnel rim material. Built once; the
    // canopy's own material is left alone. Inactive unless the rim is visible.
    private void BuildRimOverlay()
    {
        if (_rimObject != null || rimMaterial == null || canopy == null)
        {
            return;
        }

        _rimObject = new GameObject("Rim");
        _rimObject.transform.SetParent(canopy.transform, false);
        _rimObject.transform.localScale = Vector3.one * RimScale;
        _rimObject.AddComponent<MeshFilter>().sharedMesh = _sphereMesh;

        MeshRenderer rimRenderer = _rimObject.AddComponent<MeshRenderer>();
        _rimInstance = new Material(rimMaterial);
        rimRenderer.sharedMaterial = _rimInstance;
        rimRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        rimRenderer.receiveShadows = false;
        _rimObject.SetActive(false);
    }

    // Fades the bush to grayscale (0 = as it is, 1 = grey), for the world's bushes while a selection break runs: the canopy's tint goes smoothly to its luminance and its
    // texture steps through desaturated copies (CanopyGrayscale), the fruit's shader has a _Gray property set through a property block (no shared material is written).
    public void SetGray(float amount)
    {
        amount = Mathf.Clamp01(amount);
        ApplyCanopyGray(Mathf.Max(amount, _aidCanopyGray));
        amount = Mathf.Max(amount, _aidFruitGray);
        if (_fruitRenderers == null)
        {
            _fruitRenderers = new Renderer[_fruits.Count];
            for (int i = 0; i < _fruits.Count; i++)
            {
                _fruitRenderers[i] = _fruits[i] != null ? _fruits[i].GetComponent<Renderer>() : null;
            }

            _grayBlock = new MaterialPropertyBlock();
        }

        _grayBlock.SetFloat("_Gray", amount);
        foreach (Renderer r in _fruitRenderers)
        {
            if (r != null)
            {
                r.SetPropertyBlock(_grayBlock);
            }
        }
    }

    // The canopy's part of SetGray: its tint goes smoothly toward its luminance and its texture steps through desaturated copies (CanopyGrayscale).
    private void ApplyCanopyGray(float amount)
    {
        if (_canopyMaterial == null)
        {
            return;
        }

        float luminance = 0.299f * _canopyCurrent.r + 0.587f * _canopyCurrent.g + 0.114f * _canopyCurrent.b;
        _canopyMaterial.SetColor("_BaseColor", Color.Lerp(_canopyCurrent, new Color(luminance, luminance, luminance, _canopyCurrent.a), amount));
        if (_canopyTexture == null && _canopyMaterial.HasProperty("_BaseMap"))
        {
            _canopyTexture = _canopyMaterial.GetTexture("_BaseMap");
        }

        int level = Mathf.RoundToInt(amount * (CanopyGrayscale.Levels - 1));
        if (level != _grayLevel && _canopyTexture != null)
        {
            _grayLevel = level;
            _canopyMaterial.SetTexture("_BaseMap", CanopyGrayscale.Texture(_canopyTexture, level));
        }
    }

    // Makes the desaturated canopy textures (once for every bush) ahead of the first SetGray.
    public void PrepareGray()
    {
        if (_canopyMaterial != null && _canopyMaterial.HasProperty("_BaseMap"))
        {
            CanopyGrayscale.Texture(_canopyMaterial.GetTexture("_BaseMap"), 1);
        }
    }

    // Selection: the rank this bush was given (1 = the first harvested) shown as a number above the crown, facing the camera at the
    // size reference harvestRingSizeDeg (the ring itself is the crosshair's). 0 removes it. A spent bush keeps its number.
    public void SetRank(int rank, Transform camera = null)
    {
        SetLabel(rank > 0 ? rank.ToString() : null, camera);
    }

    // The same white number above the crown with any text (null or empty removes it): the rank of a selection, or the total a spent bush paid (MemoryAid).
    public void SetLabel(string text, Transform camera = null)
    {
        if (string.IsNullOrEmpty(text))
        {
            if (_rankLabel != null)
            {
                _rankLabel.gameObject.SetActive(false);
            }

            return;
        }

        if (_rankLabel == null)
        {
            var go = new GameObject("RankLabel");
            go.layer = gameObject.layer;
            go.transform.SetParent(transform, false);
            _rankLabel = go.AddComponent<TextMeshPro>();
            _rankLabel.font = UiStyle.DisplayFont;
            _rankLabel.alignment = TextAlignmentOptions.Center;
            _rankLabel.color = Color.white;
            _rankLabel.outlineColor = Color.black;
            _rankLabel.outlineWidth = 0.3f;
            _rankLabel.fontSize = 10f;
            _rankLabel.rectTransform.sizeDelta = new Vector2(10f, 4f);
        }

        _rankLabel.text = text;
        _rankLabel.gameObject.SetActive(true);
        _rankCamera = camera != null ? camera : (Camera.main != null ? Camera.main.transform : null);          // (`camera`: the selection stage's own view, when the main camera is switched off)
        PlaceRank();
    }

    private void LateUpdate()
    {
        if (_rankLabel != null && _rankLabel.gameObject.activeSelf)
        {
            PlaceRank();
        }
    }

    private void PlaceRank()
    {
        if (_rankCamera == null || canopy == null)
        {
            return;
        }

        Vector3 crown = GetWorldCenter() + transform.up * (canopy.transform.lossyScale.y * 0.5f);       // the bush's own up (a bush on a selection stage may be tipped)
        float dist = Vector3.Distance(_rankCamera.position, crown);
        if (sessionConfig == null)
        {
            return;
        }

        float degrees = sessionConfig.HarvestRingSizeDeg;
        float sizeDistance = _labelFullSizeDistance > 0f ? Mathf.Min(dist, _labelFullSizeDistance) : dist;       // beyond the cap the number keeps its world size, so it shrinks on screen
        float size = 2f * sizeDistance * Mathf.Tan(degrees * 0.5f * Mathf.Deg2Rad);
        Transform label = _rankLabel.transform;
        label.position = crown + Vector3.up * (0.4f + size * (0.5f + sessionConfig.SelectionMarkerLift));
        label.rotation = _rankCamera.rotation;
        label.localScale = Vector3.one * (size / Mathf.Max(transform.lossyScale.x, 0.0001f) * 0.25f * sessionConfig.SelectionRankScale);
    }

    // Exhausted bush: stays as a landmark and obstacle, easing into a spent look (uniformly shrunk, drab tint).
    // The blocking collider is resized to match the smaller canopy.
    public void MarkSpent()
    {
        if (_spent)
        {
            return;
        }

        _spent = true;
        isHarvested = true;
        OnSpent?.Invoke(this);                  // (a listener may take the spent look over: ShowMemoryAid)
        if (!_aidShowing)
        {
            StartCoroutine(EaseToSpent());
        }
    }

    // The memory aid of the tutorial's first tiles (MemoryAid): a fully harvested bush shows what it was like before, on its shrunk, darkened canopy: every fruit it had reappears (in its own colour,
    // smaller with the canopy) and a white number above it says what the whole bush paid. Visual only: the bush stays spent, nothing on it can be harvested.
    public void ShowMemoryAid(int totalPoints)
    {
        _aidShowing = true;                     // the bush goes straight from fully harvested to the aid's look: MarkSpent does not ease it to the plain spent look first
        StartCoroutine(RunMemoryAid(totalPoints));
    }

    private const float MemoryAidFadeSeconds = 0.25f;

    // As the last fruit's pop ends, the bush goes straight to the aid's look (no stop at the plain spent look): the spent shrink and tint, and the fruit, the canopy's grey and opacity and the number fading in over MemoryAidFadeSeconds. The fruit are "ghosts": they stay on a
    // material of their own with alpha blending (the shared fruit material is opaque), at SessionConfig.memoryAidFruitAlpha opacity and memoryAidFruitGray toward grey. The canopy goes the same way
    // (memoryAidCanopyAlpha, memoryAidCanopyGray) so the bush and its fruit feel like one thing: it is moved onto a copy of Resources/Materials/CanopyGhost, a transparent URP Lit material
    // (its shader keyword is in the build only because a material in Resources uses it).
    private System.Collections.IEnumerator RunMemoryAid(int totalPoints)
    {
        float pop = sessionConfig != null ? sessionConfig.FruitPopDuration : 0f;
        yield return new WaitForSeconds(pop + 0.05f);          // the last fruit's pop is over (it would hide a returned fruit)
        StartCoroutine(EaseToSpent());                          // the spent shrink and tint run beside the aid's fade: one move from fully harvested to the aid's look

        Material shared = null;
        for (int i = 0; i < _fruits.Count && shared == null; i++)
        {
            Renderer r = _fruits[i] != null ? _fruits[i].GetComponent<Renderer>() : null;
            shared = r != null ? r.sharedMaterial : null;
        }

        Material fade = shared != null ? new Material(shared) : null;
        Color fruitColor = fade != null ? fade.GetColor("_Color") : Color.white;
        float fruitAlpha = sessionConfig != null ? sessionConfig.MemoryAidFruitAlpha : 0.7f;
        float fruitGray = sessionConfig != null ? sessionConfig.MemoryAidFruitGray : 0.4f;
        float canopyAlpha = sessionConfig != null ? sessionConfig.MemoryAidCanopyAlpha : 0.8f;
        float canopyGray = sessionConfig != null ? sessionConfig.MemoryAidCanopyGray : 0.4f;
        if (fade != null)
        {
            fade.SetFloat("_Gray", fruitGray);
            fade.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;      // drawn after the opaque things, so what is behind a translucent fruit is there to blend with
            fade.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
            fade.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            fade.SetColor("_Color", new Color(fruitColor.r, fruitColor.g, fruitColor.b, 0f));
        }

        MakeCanopyTransparent();
        PrepareGray();
        _aidFruitGray = fruitGray;
        for (int i = 0; i < _fruits.Count; i++)
        {
            if (_fruits[i] == null)
            {
                continue;
            }

            _fruits[i].transform.localScale = _fruitLocalScale;
            Renderer r = _fruits[i].GetComponent<Renderer>();
            if (r != null && fade != null)
            {
                r.sharedMaterial = fade;
            }

            _fruits[i].SetActive(true);
        }

        _labelFullSizeDistance = sessionConfig != null ? sessionConfig.MemoryAidLabelFullSizeDistance : 0f;
        SetLabel(totalPoints.ToString());
        float elapsed = 0f;
        while (elapsed < MemoryAidFadeSeconds)
        {
            elapsed += Time.deltaTime;
            float a = Mathf.Clamp01(elapsed / MemoryAidFadeSeconds);
            if (fade != null)
            {
                fade.SetColor("_Color", new Color(fruitColor.r, fruitColor.g, fruitColor.b, a * fruitAlpha));
            }

            SetCanopyAid(a, canopyAlpha, canopyGray);
            SetLabelAlpha(a);
            yield return null;
        }

        if (fade != null)
        {
            fade.SetColor("_Color", new Color(fruitColor.r, fruitColor.g, fruitColor.b, fruitAlpha));
        }

        SetCanopyAid(1f, canopyAlpha, canopyGray);
        SetLabelAlpha(1f);
    }

    // The canopy's material becomes a copy of the transparent CanopyGhost (keeping every property the bush's own has: texture, tint, smoothness and so on).
    private void MakeCanopyTransparent()
    {
        Material ghost = Resources.Load<Material>("Materials/CanopyGhost");
        if (ghost == null || _canopyMaterial == null || _canopyRenderer == null)
        {
            return;
        }

        var instance = new Material(ghost);
        Shader shader = instance.shader;
        for (int i = 0; i < shader.GetPropertyCount(); i++)
        {
            string name = shader.GetPropertyName(i);
            if (name == "_Surface" || name == "_Blend" || name == "_SrcBlend" || name == "_DstBlend" || name == "_SrcBlendAlpha" || name == "_DstBlendAlpha" || name == "_ZWrite" || !_canopyMaterial.HasProperty(name))
            {
                continue;
            }

            switch (shader.GetPropertyType(i))
            {
                case UnityEngine.Rendering.ShaderPropertyType.Color: instance.SetColor(name, _canopyMaterial.GetColor(name)); break;
                case UnityEngine.Rendering.ShaderPropertyType.Vector: instance.SetVector(name, _canopyMaterial.GetVector(name)); break;
                case UnityEngine.Rendering.ShaderPropertyType.Float:
                case UnityEngine.Rendering.ShaderPropertyType.Range: instance.SetFloat(name, _canopyMaterial.GetFloat(name)); break;
                case UnityEngine.Rendering.ShaderPropertyType.Texture: instance.SetTexture(name, _canopyMaterial.GetTexture(name)); break;
            }
        }

        Material old = _canopyMaterial;
        _canopyMaterial = instance;
        _canopyRenderer.material = instance;
        Discard(old);
    }

    // `blend` 0 to 1: the canopy's opacity goes from solid to `alpha` and its grey from none to `gray` (kept through a selection break's own grey: SetGray).
    private void SetCanopyAid(float blend, float alpha, float gray)
    {
        _canopyCurrent.a = Mathf.Lerp(1f, alpha, blend);
        _aidCanopyGray = gray * blend;
        ApplyCanopyGray(_aidCanopyGray);
    }

    private void SetLabelAlpha(float alpha)
    {
        if (_rankLabel != null)
        {
            _rankLabel.alpha = alpha;
            _rankLabel.outlineColor = new Color(0f, 0f, 0f, alpha);
        }
    }

    private System.Collections.IEnumerator EaseToSpent()
    {
        Transform canopyTransform = canopy.transform;
        Vector3 startScale = canopyTransform.localScale;
        Vector3 endScale = startScale * sessionConfig.SpentScale;
        Color endColor = _canopyBaseColor * sessionConfig.SpentTint;
        float duration = Mathf.Max(sessionConfig.SpentTransitionDuration, 0.0001f);

        CapsuleCollider blocker = GetComponent<CapsuleCollider>();
        float startRadius = blocker != null ? blocker.radius : 0f;
        float startHeight = blocker != null ? blocker.height : 0f;

        float elapsed = 0f;
        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(elapsed / duration));
            canopyTransform.localScale = Vector3.Lerp(startScale, endScale, t);
            if (_canopyMaterial != null)
            {
                float alpha = _canopyCurrent.a;
                _canopyCurrent = Color.Lerp(_canopyBaseColor, endColor, t);
                _canopyCurrent.a = alpha;                          // (the memory aid fades the canopy's opacity beside this)
                ApplyCanopyGray(_aidCanopyGray);                    // the tint, with the aid's grey on it
            }

            if (blocker != null)
            {
                blocker.radius = Mathf.Lerp(startRadius, startRadius * sessionConfig.SpentScale, t);
                blocker.height = Mathf.Lerp(startHeight, startHeight * sessionConfig.SpentScale, t);
            }

            yield return null;
        }
    }

    // The bush that was not chosen shrinks away and is hidden. It stops being harvestable at once (isHarvested is what
    // HarvestManager skips), so it cannot be switched to during the fade.
    public void ShrinkAwayAndHide(float duration)
    {
        isHarvested = true;
        StartCoroutine(ShrinkAway(Mathf.Max(duration, 0.0001f)));
    }

    private System.Collections.IEnumerator ShrinkAway(float duration)
    {
        Vector3 start = transform.localScale;
        float elapsed = 0f;
        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(elapsed / duration));
            transform.localScale = Vector3.Lerp(start, start * 0.001f, t);   // not exactly zero: a zero-scale collider logs warnings
            yield return null;
        }

        gameObject.SetActive(false);
    }

    // Pre-drawn reward for the next fruit to be taken, or -1 when none is stored for it.
    public int NextFruitReward()
    {
        int taken = FruitCount - FruitsRemaining;
        return fruitRewards != null && taken >= 0 && taken < fruitRewards.Length ? fruitRewards[taken] : -1;
    }

    public float Evaluate(RewardFunction rf)
    {
        return rf.Evaluate(attributes);
    }

    // Marks the fruit collected and plays a short shrink-out before hiding it.
    public void CollectFruit(int index, float popDuration)
    {
        if (index < 0 || index >= _fruits.Count || _collected[index])
        {
            return;
        }

        _collected[index] = true;
        GameObject fruit = _fruits[index];
        if (fruit != null)
        {
            SpawnBurst(fruit);
            StartCoroutine(PopFruit(fruit, popDuration));
        }
    }

    // Continuing an interrupted session: marks `count` fruits as already taken, without the pop or the burst (which fruits is
    // not recorded, only how many). A bush left with none turns spent.
    public void RestoreCollected(int count)
    {
        for (int i = 0; i < _fruits.Count && count > 0; i++)
        {
            if (!_collected[i])
            {
                _collected[i] = true;
                _fruits[i]?.SetActive(false);
                count--;
            }
        }

        if (FruitsRemaining == 0)
        {
            PartialProgress = 0f;
            MarkSpent();
        }
    }

    // A few small spheres in the fruit's own (unlit) material fly outward and shrink away.
    private void SpawnBurst(GameObject fruit)
    {
        int count = sessionConfig != null ? sessionConfig.BurstCount : 0;
        MeshRenderer source = fruit.GetComponent<MeshRenderer>();
        if (count <= 0 || source == null || _sphereMesh == null)
        {
            return;
        }

        float size = sessionConfig.BurstSize;
        Vector3 origin = fruit.transform.position;
        var pieces = new Transform[count];
        var velocities = new Vector3[count];
        for (int i = 0; i < count; i++)
        {
            var piece = new GameObject("FruitBurst");
            piece.layer = gameObject.layer;
            piece.transform.position = origin;
            piece.transform.localScale = Vector3.one * size;
            piece.AddComponent<MeshFilter>().sharedMesh = _sphereMesh;
            MeshRenderer r = piece.AddComponent<MeshRenderer>();
            r.sharedMaterial = source.sharedMaterial;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            pieces[i] = piece.transform;
            Vector3 dir = UnityEngine.Random.onUnitSphere;
            dir.y = Mathf.Abs(dir.y) * 0.6f + 0.3f;
            velocities[i] = dir.normalized * sessionConfig.BurstSpeed * UnityEngine.Random.Range(0.6f, 1.2f);
        }

        StartCoroutine(RunBurst(pieces, velocities, size, sessionConfig.BurstDuration));
    }

    private System.Collections.IEnumerator RunBurst(Transform[] pieces, Vector3[] velocities, float size, float duration)
    {
        float elapsed = 0f;
        duration = Mathf.Max(duration, 0.0001f);
        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.Clamp01(elapsed / duration);
            for (int i = 0; i < pieces.Length; i++)
            {
                if (pieces[i] == null)
                {
                    continue;
                }

                velocities[i].y -= 6f * Time.deltaTime;
                pieces[i].position += velocities[i] * Time.deltaTime;
                pieces[i].localScale = Vector3.one * size * (1f - t * t);
            }

            yield return null;
        }

        for (int i = 0; i < pieces.Length; i++)
        {
            if (pieces[i] != null)
            {
                Discard(pieces[i].gameObject);
            }
        }
    }

    // Index of the uncollected fruit nearest to the given world point (the camera), or -1 if none remain.
    public int NextFruitIndexTowards(Vector3 worldPoint)
    {
        int best = -1;
        float bestDist = float.MaxValue;
        for (int i = 0; i < _fruits.Count; i++)
        {
            if (_collected[i] || _fruits[i] == null)
            {
                continue;
            }

            float d = (_fruits[i].transform.position - worldPoint).sqrMagnitude;
            if (d < bestDist)
            {
                bestDist = d;
                best = i;
            }
        }

        return best;
    }

    private System.Collections.IEnumerator PopFruit(GameObject fruit, float duration)
    {
        Vector3 startScale = fruit.transform.localScale;
        float elapsed = 0f;
        while (elapsed < duration && fruit != null)
        {
            elapsed += Time.deltaTime;
            fruit.transform.localScale = startScale * (1f - Mathf.Clamp01(elapsed / Mathf.Max(duration, 0.0001f)));
            yield return null;
        }

        if (fruit != null)
        {
            fruit.SetActive(false);
        }
    }

    public Vector3 GetWorldCenter()
    {
        return canopy != null ? canopy.transform.position : transform.position;
    }

    // Middle of the visible part of the bush: the canopy is a half-buried ellipsoid, so its center is at ground level
    // and the visible part reaches up one half-height; its middle is a quarter of the full height above the center.
    public Vector3 GetVisibleCenter()
    {
        Vector3 center = GetWorldCenter();
        return canopy != null ? center + transform.up * (canopy.transform.lossyScale.y * 0.25f) : center;
    }

    public Vector3 GetFruitWorldPosition(int index)
    {
        if (index < 0 || index >= _fruits.Count || _fruits[index] == null)
        {
            return GetWorldCenter();
        }

        return _fruits[index].transform.position;
    }

    public void SetTerrainManager(TerrainManager tm)
    {
        terrainManager = tm;
    }

    // level: 0-1 graded cue while approaching; selected: this is the bush Space would harvest (or is harvesting).
    // `emphasized` (a selection): the selected bush gets a bigger, brighter halo, so it shows at the selection's distance.
    public void SetHighlight(float level, bool selected, bool emphasized = false)
    {
        _highlightLevel = Mathf.Clamp01(level);
        _highlightSelected = selected;
        _highlightEmphasis = emphasized;
    }
}
