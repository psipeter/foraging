using System.Collections.Generic;
using UnityEngine;

// The tutorial's invisible walls (SessionConfig.patchWalls = how many patches are boxed in): from the first harvest in a patch (the hexagonal tile of the bush) the player is held inside it by a wall
// on every side that borders another tile, until every bush of the patch is spent; then the walls go. It keeps participants from leaving early (and so from starting a selection before they have
// harvested the whole patch). A wall is a box collider on the Tree layer (the player's slide-around-bushes cast stops at it) and has no graphics at all (PI, 2026-12-04: a translucent panel
// was tried and read as a milky veil). Coming within a few units of a wall for the first time in a patch fires OnWallTouched (the tutorial's `wall_touch` hint, which tells the participant why
// they stop). The spent bushes of a patch are tracked through Tree.OnSpent, so a resume restores them: a partly harvested patch is boxed in again. Logged: `patch_wall_up` (tile, n),
// `patch_wall_touch` (tile), `patch_wall_down` (tile, n).
public class PatchBoundary : MonoBehaviour
{
    private const float Inset = 1.5f;              // the wall stands this far inside the tile's edge (the player stops short of it by their own radius)
    private const float Height = 14f;
    private const float Depth = 3f;                // below the lowest ground along the wall
    private const float Thickness = 1f;
    private const float TouchDistance = 3f;

    public static event System.Action OnWallTouched;

    private SessionConfig _config;
    private WorldData _world;
    private TerrainManager _terrain;
    private PlayerController _player;
    private DataLogger _log;
    private readonly Dictionary<int, int> _tileBushes = new Dictionary<int, int>();
    private readonly Dictionary<int, HashSet<int>> _spentInTile = new Dictionary<int, HashSet<int>>();
    private readonly HashSet<int> _completedTiles = new HashSet<int>();
    private readonly List<(Vector3 point, Vector3 outward, Vector3 along, float half)> _planes = new List<(Vector3, Vector3, Vector3, float)>();
    private int _active = -1;
    private bool _touched;
    private GameObject _walls;

    public static PatchBoundary Create(SessionConfig config, WorldData world, TerrainManager terrain, PlayerController player, DataLogger log)
    {
        if (config == null || config.PatchWalls <= 0 || world == null || !world.HasTiles || player == null)
        {
            return null;
        }

        var go = new GameObject("PatchBoundary");
        var boundary = go.AddComponent<PatchBoundary>();
        boundary._config = config;
        boundary._world = world;
        boundary._terrain = terrain;
        boundary._player = player;
        boundary._log = log;
        for (int i = 0; i < world.TreeCount; i++)
        {
            int tile = world.NearestTile(world.TreePos[2 * i], world.TreePos[2 * i + 1]);
            boundary._tileBushes[tile] = (boundary._tileBushes.TryGetValue(tile, out int n) ? n : 0) + 1;
        }

        return boundary;
    }

    private void OnEnable()
    {
        HarvestManager.OnHarvestBoutStarted += HandleBoutStarted;
        Tree.OnSpent += HandleSpent;
    }

    private void OnDisable()
    {
        HarvestManager.OnHarvestBoutStarted -= HandleBoutStarted;
        Tree.OnSpent -= HandleSpent;
    }

    private int TileOf(Tree tree)
    {
        Vector3 p = tree.transform.position;
        return _world.NearestTile(p.x, p.z);
    }

    private bool Complete(int tile)
    {
        return _spentInTile.TryGetValue(tile, out HashSet<int> spent) && _tileBushes.TryGetValue(tile, out int total) && spent.Count >= total;
    }

    private bool Budget => _completedTiles.Count < _config.PatchWalls;

    private void HandleBoutStarted(Tree tree)
    {
        if (tree == null || SelectionBreak.Active || _active >= 0 || !Budget)
        {
            return;
        }

        int tile = TileOf(tree);
        if (!Complete(tile))
        {
            Raise(tile);
        }
    }

    private void HandleSpent(Tree tree)
    {
        if (tree == null || SelectionBreak.Active)
        {
            return;
        }

        int tile = TileOf(tree);
        if (!_spentInTile.TryGetValue(tile, out HashSet<int> spent))
        {
            _spentInTile[tile] = spent = new HashSet<int>();
        }

        spent.Add(tree.treeId);
        if (Complete(tile))
        {
            if (_completedTiles.Add(tile) && _active == tile)
            {
                Lower();
            }
        }
        else if (_active < 0 && Budget)
        {
            Raise(tile);                               // a patch begun before a reload: boxed in again
        }
    }

    private void Raise(int tile)
    {
        _active = tile;
        _touched = false;
        _planes.Clear();
        BuildWalls(tile);
        _log?.LogEvent("patch_wall_up", payload: Json.Obj(("tile", tile), ("n", _completedTiles.Count + 1)));
    }

    private void Lower()
    {
        int tile = _active;
        _active = -1;
        _planes.Clear();
        if (_walls != null)
        {
            Destroy(_walls);
            _walls = null;
        }

        _log?.LogEvent("patch_wall_down", payload: Json.Obj(("tile", tile), ("n", _completedTiles.Count)));
    }

    // A wall on each side of the tile that borders another tile: on the perpendicular bisector of the two centres, a little inside, as long as the tile's edge (the circumradius) and a little more.
    private void BuildWalls(int tile)
    {
        float[] centres = _world.TileCentres;
        Vector3 here = new Vector3(centres[2 * tile], 0f, centres[2 * tile + 1]);
        float radius = _world.TileRadius;
        float pitch = Mathf.Sqrt(3f) * radius;
        _walls = new GameObject("PatchWalls");
        int layer = LayerMask.NameToLayer("Tree");
        for (int j = 0; j * 2 + 1 < centres.Length; j++)
        {
            if (j == tile)
            {
                continue;
            }

            Vector3 there = new Vector3(centres[2 * j], 0f, centres[2 * j + 1]);
            if (Vector3.Distance(here, there) > pitch * 1.25f)
            {
                continue;
            }

            Vector3 outward = (there - here).normalized;
            Vector3 along = new Vector3(-outward.z, 0f, outward.x);
            Vector3 mid = (here + there) * 0.5f - outward * Inset;
            float length = radius + 3f;
            float lowest = float.MaxValue;
            for (int k = -2; k <= 2; k++)
            {
                Vector3 p = mid + along * (length * 0.25f * k);
                lowest = Mathf.Min(lowest, _terrain != null ? _terrain.SampleElevation(p.x, p.z) : 0f);
            }

            var wall = new GameObject("PatchWall");
            wall.layer = layer;
            wall.transform.SetParent(_walls.transform, false);
            wall.transform.position = new Vector3(mid.x, lowest - Depth + Height * 0.5f, mid.z);
            wall.transform.rotation = Quaternion.LookRotation(outward, Vector3.up);
            var box = wall.AddComponent<BoxCollider>();
            box.size = new Vector3(length, Height, Thickness);
            _planes.Add((mid, outward, along, length * 0.5f));
        }
    }

    private void Update()
    {
        if (_active < 0 || _touched || _player == null)
        {
            return;
        }

        Vector3 p = _player.transform.position;
        foreach (var plane in _planes)
        {
            Vector3 d = p - plane.point;
            if (Vector3.Dot(d, plane.outward) > -TouchDistance && Mathf.Abs(Vector3.Dot(d, plane.along)) <= plane.half)
            {
                _touched = true;
                _log?.LogEvent("patch_wall_touch", payload: Json.Obj(("tile", _active)));
                OnWallTouched?.Invoke();
                return;
            }
        }
    }
}
