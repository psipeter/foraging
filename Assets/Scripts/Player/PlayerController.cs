using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Rigidbody))]
public class PlayerController : MonoBehaviour
{
    public float moveSpeed = 5f;
    public SessionConfig sessionConfig;
    [SerializeField] private TerrainManager terrainManager;
    [SerializeField] private float groundOffset = 1.0f;
    [SerializeField] private CameraController cameraController;

    private Rigidbody playerRigidbody;
    private CapsuleCollider _capsuleCollider;
    private Vector2 moveInput;
    private bool _staleForward, _staleBack, _staleLeft, _staleRight, _staleHarvest;
    private Vector2 _rawMove;           // what the movement keys say now, whether or not the player may walk (a key held through a stationary stretch walks the moment it ends)
    private bool _frozen;
    private bool _movementLocked;
    private bool _stationary;
    private bool _harvestHeld;
    private bool _harvestPressed;

    // Session end: no movement and no looking.
    public bool IsFrozen => _frozen;
    public float GroundOffset => groundOffset;
    public bool HarvestHeld => _harvestHeld;
    // Raw W/S/A/D input (the DataLogger records which keys are held).
    public Vector2 MoveInput => moveInput;

    // The keys the game believes are held, as the trajectory's `keys` bitfield (1 forward, 2 back, 4 harvest).
    public int HeldKeys => (moveInput.y > 0.01f ? 1 : 0) | (moveInput.y < -0.01f ? 2 : 0) | (_harvestHeld ? 4 : 0);

    // Forgets every held key (InputGuard: a key released while the window was elsewhere never sent its release).
    public void ResetInput()
    {
        _rawMove = Vector2.zero;
        moveInput = Vector2.zero;
        _harvestHeld = false;
        _harvestPressed = false;
    }

    private void Awake()
    {
        playerRigidbody = GetComponent<Rigidbody>();
        if (cameraController == null)
        {
            cameraController = GetComponent<CameraController>();
        }

        // Non-kinematic physics, no gravity, locked rotation for capsule movement. Facing direction
        // lives on the camera (see CameraController), not on this body.
        playerRigidbody.isKinematic = false;
        playerRigidbody.useGravity = false;
        playerRigidbody.constraints = RigidbodyConstraints.FreezeRotationX |
                                      RigidbodyConstraints.FreezeRotationY |
                                      RigidbodyConstraints.FreezeRotationZ;
        playerRigidbody.interpolation = RigidbodyInterpolation.Interpolate;

        // Ensure a capsule collider with a low-friction physics material.
        _capsuleCollider = GetComponent<CapsuleCollider>();
        if (_capsuleCollider == null)
        {
            _capsuleCollider = gameObject.AddComponent<CapsuleCollider>();
        }

        PhysicsMaterial mat = new PhysicsMaterial("PlayerCapsuleMaterial")
        {
            dynamicFriction = 0f,
            staticFriction = 0f,
            bounciness = 0f,
            frictionCombine = PhysicsMaterialCombine.Minimum,
            bounceCombine = PhysicsMaterialCombine.Minimum
        };
        _capsuleCollider.material = mat;
    }

    private void FixedUpdate()
    {
        // Harvesting locks walking only (looking stays free); session end freezes everything.
        if (_frozen || _movementLocked || _stationary)
        {
            if (playerRigidbody != null)
            {
                playerRigidbody.linearVelocity = Vector3.zero;
                // The last step of a walk moved the body after its height was set, so a player who stops would stay at the height of the step before; replay and visibility assume the terrain's height under the player.
                SnapToGround(playerRigidbody.position);
            }

            return;
        }

        Vector3 currentPos = playerRigidbody.position;
        // W/S move along the camera's heading at full speed; A/D are ignored. The WASD composite is normalized,
        // so W+A would read as y = 0.71; use only its sign so holding A/D never slows the walk.
        float forward = Mathf.Abs(moveInput.y) > 0.01f ? Mathf.Sign(moveInput.y) : 0f;
        float yaw = cameraController != null ? cameraController.Yaw : 0f;
        Vector3 desiredVelocity = Quaternion.Euler(0f, yaw, 0f) * new Vector3(0f, 0f, forward) * moveSpeed;

        // Mountains are unclimbable: refuse movement into non-walkable terrain, sliding along it when
        // one axis is still free. (Height is a raycast snap, so physics would not stop the player.)
        if (terrainManager != null && (desiredVelocity.x != 0f || desiredVelocity.z != 0f))
        {
            float nextX = currentPos.x + desiredVelocity.x * Time.fixedDeltaTime;
            float nextZ = currentPos.z + desiredVelocity.z * Time.fixedDeltaTime;
            if (!terrainManager.IsWalkable(nextX, nextZ))
            {
                if (terrainManager.IsWalkable(nextX, currentPos.z))
                {
                    desiredVelocity.z = 0f;
                }
                else if (terrainManager.IsWalkable(currentPos.x, nextZ))
                {
                    desiredVelocity.x = 0f;
                }
                else
                {
                    desiredVelocity.x = 0f;
                    desiredVelocity.z = 0f;
                }
            }
        }

        Vector3 v = playerRigidbody.linearVelocity;
        v.x = desiredVelocity.x;
        v.z = desiredVelocity.z;
        playerRigidbody.linearVelocity = v;

        SnapToGround(currentPos);
    }

    private void SnapToGround(Vector3 at)
    {
        float targetY = GroundTargetY(at);

        float yDiff = Mathf.Abs(playerRigidbody.position.y - targetY);
        // Tight threshold: the camera sits at eye level, so larger height steps would read as jitter.
        if (yDiff > 0.001f)
        {
            Vector3 pos = playerRigidbody.position;
            pos.y = targetY;
            playerRigidbody.position = pos;

            Vector3 v = playerRigidbody.linearVelocity;
            v.y = 0f;
            playerRigidbody.linearVelocity = v;
        }
    }

    // Terrain following is a raycast in FixedUpdate, which does not run while the game is paused (instruction
    // screens set Time.timeScale to 0). Snap to the ground at startup and keep snapping while paused, so the
    // camera never shows a frame below (or above) the new world's terrain before the first step.
    private void Start()
    {
        SnapToTerrain();
    }

    private void Update()
    {
        if (Time.timeScale <= 0f)
        {
            SnapToTerrain();
        }
    }

    private void SnapToTerrain()
    {
        if (terrainManager == null || playerRigidbody == null)
        {
            return;
        }

        Vector3 pos = playerRigidbody.position;
        float targetY = GroundTargetY(pos);
        if (Mathf.Abs(pos.y - targetY) <= 0.001f)
        {
            return;
        }

        pos.y = targetY;
        playerRigidbody.position = pos;
        transform.position = pos;   // a paused physics step would not move the transform (interpolation)
    }

    // Height the player should stand at over `pos`: the terrain surface (collider raycast, falling back to the
    // terrain grid before the collider exists) plus the ground offset.
    private float GroundTargetY(Vector3 pos)
    {
        if (terrainManager == null)
        {
            return pos.y;
        }

        Vector3 rayOrigin = new Vector3(pos.x, pos.y + 5f, pos.z);
        int mask = terrainManager.GroundObject != null ? (1 << terrainManager.GroundObject.layer) : -1;

        if (Physics.Raycast(rayOrigin, Vector3.down, out RaycastHit hit, 100f, mask, QueryTriggerInteraction.Ignore))
        {
            return hit.point.y + groundOffset;
        }

        return terrainManager.SampleElevation(pos.x, pos.z) + groundOffset;
    }

    // Moves the player to (x, z) standing on the terrain (a resumed session puts the player back where they were).
    public void TeleportTo(float x, float z)
    {
        float y = terrainManager != null ? terrainManager.SampleElevation(x, z) + groundOffset : transform.position.y;
        Vector3 pos = new Vector3(x, y, z);
        if (playerRigidbody != null)
        {
            playerRigidbody.position = pos;
            playerRigidbody.linearVelocity = Vector3.zero;
        }

        transform.position = pos;
    }

    public void OnMove(InputAction.CallbackContext context)
    {

        if (context.canceled)
        {
            _rawMove = Vector2.zero;
        }
        else if (context.performed)
        {
            _rawMove = context.ReadValue<Vector2>();
        }

        ApplyMove();
    }

    // What the movement keys say, less the keys Unity holds that the participant does not (InputGuard); a stationary player (a selection) has no walking input at all, so no walking key is
    // read or logged as held.
    private void ApplyMove()
    {
        Vector2 move = _rawMove;
        if ((_staleForward && move.y > 0f) || (_staleBack && move.y < 0f))
        {
            move.y = 0f;
        }

        if ((_staleLeft && move.x < 0f) || (_staleRight && move.x > 0f))
        {
            move.x = 0f;
        }

        moveInput = _stationary ? Vector2.zero : move;
    }

    // Keys Unity holds down that the browser says are up (a release Unity never got): ignored until they are really released or pressed again.
    public void SetStaleKeys(bool forward, bool back, bool left, bool right, bool harvest)
    {
        _staleForward = forward;
        _staleBack = back;
        _staleLeft = left;
        _staleRight = right;
        _staleHarvest = harvest;
        if (harvest)
        {
            _harvestHeld = false;
        }

        ApplyMove();
    }

    public bool AnyStaleKey => _staleForward || _staleBack || _staleLeft || _staleRight || _staleHarvest;

    // Space: started = pressed, canceled = released (Invoke Unity Events fires all phases).
    public void OnHarvest(InputAction.CallbackContext context)
    {
        if (context.started)
        {
            if (_staleHarvest)
            {
                return;
            }

            _harvestHeld = true;
            _harvestPressed = true;
        }
        else if (context.canceled)
        {
            _harvestHeld = false;
        }
    }

    // True once per Space press; the caller decides whether a press can start a harvest.
    public bool ConsumeHarvestPress()
    {
        bool pressed = _harvestPressed;
        _harvestPressed = false;
        return pressed;
    }

    // A selection: the player stands where they are for the whole block (looking stays free). Unlike the harvest lock, a bout ending does not release it.
    public void SetStationary(bool stationary)
    {
        _stationary = stationary;
        ApplyMove();
    }

    public void SetMovementLocked(bool locked)
    {
        _movementLocked = locked;
    }

    public void SetFrozen(bool frozen)
    {
        _frozen = frozen;
        if (frozen)
        {
            moveInput = Vector2.zero;
            if (playerRigidbody != null)
            {
                playerRigidbody.linearVelocity = Vector3.zero;
            }
        }
    }
}
