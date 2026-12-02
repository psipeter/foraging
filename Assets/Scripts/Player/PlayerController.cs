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
    private bool _blocked;                                   // the mouse is not connected: no key reaches the game (PointerLockGuard.InputBlocked)
    private bool _ignoreForward, _ignoreBack, _ignoreLeft, _ignoreRight, _ignoreHarvest;       // keys that were down when the mouse came back: ignored until they are up or pressed again
    private int _downsForward, _downsBack, _downsLeft, _downsRight, _downsHarvest;               // KeyEvents.Count of each at that moment
    private Vector2 _rawMove;           // what the movement keys say now, whether or not the player may walk (a key held through a stationary stretch walks the moment it ends)
    private bool _frozen;
    private bool _movementLocked;
    private bool _stationary;
    private bool _harvestHeld;
    private bool _harvestPressed;
    private int _treeMask;
    private const float SlideSkin = 0.05f;       // how far past this step the cast looks, so a bush is met before the physics contact is

    // Session end: no movement and no looking.
    public bool IsFrozen => _frozen;
    public float GroundOffset => groundOffset;
    public bool HarvestHeld => _harvestHeld;
    // Raw W/S/A/D input (the DataLogger records which keys are held).
    public Vector2 MoveInput => moveInput;

    // The keys the game believes are held, as the trajectory's `keys` bitfield (1 forward, 2 back, 4 harvest).
    public int HeldKeys => (moveInput.y > 0.01f ? 1 : 0) | (moveInput.y < -0.01f ? 2 : 0) | (_harvestHeld ? 4 : 0);

    // The keys being ignored after the mouse came back, as bits (1 W, 2 S, 4 A, 8 D, 16 Space); the DataLogger notes it.
    public int IgnoredKeys => (_ignoreForward ? 1 : 0) | (_ignoreBack ? 2 : 0) | (_ignoreLeft ? 4 : 0) | (_ignoreRight ? 8 : 0) | (_ignoreHarvest ? 16 : 0);

    private void Awake()
    {
        KeyEvents.Install();
        playerRigidbody = GetComponent<Rigidbody>();
        _treeMask = LayerMask.GetMask("Tree");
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

        if (sessionConfig != null && sessionConfig.SlideAroundBushes && (desiredVelocity.x != 0f || desiredVelocity.z != 0f))
        {
            desiredVelocity = SlideAroundBushes(currentPos, desiredVelocity, sessionConfig.SlideMinSpeedFraction);
        }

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

    // A bush in the way: drop the part of the motion that goes into its canopy and keep the rest (a slide along the surface); a walk nearly straight at it would keep next to nothing,
    // so it turns to the tangent on the side the bush's centre is not (to the right when dead centre) at no less than `minFraction` of the speed. Two casts, for a second bush met on the slide.
    private Vector3 SlideAroundBushes(Vector3 at, Vector3 velocity, float minFraction)
    {
        Vector3 scale = transform.lossyScale;
        float radius = _capsuleCollider.radius * Mathf.Max(Mathf.Abs(scale.x), Mathf.Abs(scale.z));
        float half = Mathf.Max(0f, _capsuleCollider.height * Mathf.Abs(scale.y) * 0.5f - radius);
        Vector3 centre = at + Vector3.Scale(_capsuleCollider.center, scale);
        float speed = velocity.magnitude;
        for (int pass = 0; pass < 2; pass++)
        {
            Vector3 heading = velocity.normalized;
            float distance = velocity.magnitude * Time.fixedDeltaTime + SlideSkin;
            if (!Physics.CapsuleCast(centre + Vector3.up * half, centre - Vector3.up * half, radius, heading, out RaycastHit hit, distance, _treeMask, QueryTriggerInteraction.Ignore))
            {
                break;
            }

            Vector3 normal = new Vector3(hit.normal.x, 0f, hit.normal.z);
            if (normal.sqrMagnitude < 1e-6f || Vector3.Dot(velocity, normal) >= 0f)
            {
                break;
            }

            normal.Normalize();
            Vector3 slide = velocity - normal * Vector3.Dot(velocity, normal);
            float least = speed * minFraction;
            if (slide.magnitude < least * 1.0001f)
            {
                Vector3 tangent = new Vector3(-normal.z, 0f, normal.x);
                Vector3 toBush = hit.collider.transform.position - at;
                float centreSide = velocity.z * toBush.x - velocity.x * toBush.z;      // > 0: the bush's centre is to the right of the heading
                Vector3 right = new Vector3(velocity.z, 0f, -velocity.x);
                if (Vector3.Dot(tangent, right) * (centreSide > 0f ? 1f : -1f) > 0f)
                {
                    tangent = -tangent;
                }

                slide = tangent.normalized * least;
            }

            velocity = slide;
        }

        return velocity;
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
        UpdateInputGate();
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

    // The keys reach the game only while the mouse is connected (PointerLockGuard.InputBlocked: the mouse released, Escape, another window, the browser's pause). While it is not, the player has no
    // walking or harvesting input at all, whatever Unity thinks is held. When it comes back every key that is down at that moment is ignored until it is up or the participant presses it again
    // (the browser sees a new keydown, KeyEvents): a key released while the mouse was away may never have sent its release, and Unity would go on holding it, so a key that is down with no new keydown
    // is a stale one. A key the participant still holds sends key repeats and counts as pressed again at once.
    private void UpdateInputGate()
    {
        bool blocked = PointerLockGuard.InputBlocked;
        Keyboard keyboard = Keyboard.current;
        if (blocked != _blocked)
        {
            _blocked = blocked;
            if (!blocked && keyboard != null)
            {
                _ignoreForward = keyboard.wKey.isPressed;
                _ignoreBack = keyboard.sKey.isPressed;
                _ignoreLeft = keyboard.aKey.isPressed;
                _ignoreRight = keyboard.dKey.isPressed;
                _ignoreHarvest = keyboard.spaceKey.isPressed;
                _downsForward = KeyEvents.Count("KeyW");
                _downsBack = KeyEvents.Count("KeyS");
                _downsLeft = KeyEvents.Count("KeyA");
                _downsRight = KeyEvents.Count("KeyD");
                _downsHarvest = KeyEvents.Count("Space");
            }
        }

        bool wasIgnoringHarvest = _ignoreHarvest;
        if (!blocked && keyboard != null)
        {
            _ignoreForward &= keyboard.wKey.isPressed && KeyEvents.Count("KeyW") == _downsForward;
            _ignoreBack &= keyboard.sKey.isPressed && KeyEvents.Count("KeyS") == _downsBack;
            _ignoreLeft &= keyboard.aKey.isPressed && KeyEvents.Count("KeyA") == _downsLeft;
            _ignoreRight &= keyboard.dKey.isPressed && KeyEvents.Count("KeyD") == _downsRight;
            _ignoreHarvest &= keyboard.spaceKey.isPressed && KeyEvents.Count("Space") == _downsHarvest;
        }

        if (wasIgnoringHarvest && !_ignoreHarvest && keyboard != null && keyboard.spaceKey.isPressed)
        {
            _harvestHeld = true;                // Space was down (a stale hold) and is pressed again: the press Unity could not report starts the harvest
            _harvestPressed = true;
        }

        if (blocked || _ignoreHarvest)
        {
            _harvestHeld = false;
        }

        ApplyMove();
    }

    // What the movement keys say, less the keys being ignored; a blocked player and a stationary one (a selection) have no walking input at all, so no walking key is read or logged as held.
    private void ApplyMove()
    {
        Vector2 move = _rawMove;
        if ((_ignoreForward && move.y > 0f) || (_ignoreBack && move.y < 0f))
        {
            move.y = 0f;
        }

        if ((_ignoreLeft && move.x < 0f) || (_ignoreRight && move.x > 0f))
        {
            move.x = 0f;
        }

        moveInput = _stationary || _blocked ? Vector2.zero : move;
    }

    // Space: started = pressed, canceled = released (Invoke Unity Events fires all phases).
    public void OnHarvest(InputAction.CallbackContext context)
    {
        if (context.started)
        {
            if (_blocked || _ignoreHarvest)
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
