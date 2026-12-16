(function () {
  const canvas = document.getElementById('bg-3d-canvas');
  if (!canvas || typeof THREE === 'undefined') return;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
  camera.position.z = 26;

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  // Primary 3D Wireframe TorusKnot (Matches the glowing 3D mesh in the video)
  const geometry = new THREE.TorusKnotGeometry(9.5, 2.6, 130, 20);
  const material = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    wireframe: true,
    transparent: true,
    opacity: 0.16
  });
  const wireframeMesh = new THREE.Mesh(geometry, material);
  wireframeMesh.position.set(4, 0, -4);
  scene.add(wireframeMesh);

  // Inner Glowing Core Geometry
  const coreGeo = new THREE.IcosahedronGeometry(4.5, 1);
  const coreMat = new THREE.MeshBasicMaterial({
    color: 0x0ea5e9,
    wireframe: true,
    transparent: true,
    opacity: 0.12
  });
  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  coreMesh.position.set(4, 0, -4);
  scene.add(coreMesh);

  // Floating Cyber Dust Particles
  const particleCount = 450;
  const posArray = new Float32Array(particleCount * 3);
  for (let i = 0; i < particleCount * 3; i++) {
    posArray[i] = (Math.random() - 0.5) * 65;
  }
  const particlesGeo = new THREE.BufferGeometry();
  particlesGeo.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
  const particlesMat = new THREE.PointsMaterial({
    size: 0.16,
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.55
  });
  const particleSystem = new THREE.Points(particlesGeo, particlesMat);
  scene.add(particleSystem);

  // Mouse Parallax Depth
  let targetX = 0;
  let targetY = 0;
  window.addEventListener('mousemove', (e) => {
    targetX = (e.clientX / window.innerWidth - 0.5) * 0.6;
    targetY = (e.clientY / window.innerHeight - 0.5) * 0.6;
  });

  // Expose State Switcher for DevSec Shield / Accepted / Normal
  window.setScene3DState = function (state) {
    if (state === 'danger') {
      material.color.setHex(0xef4444);
      material.opacity = 0.28;
      coreMat.color.setHex(0xf87171);
      particlesMat.color.setHex(0xef4444);
    } else if (state === 'success') {
      material.color.setHex(0x10b981);
      material.opacity = 0.22;
      coreMat.color.setHex(0x34d399);
      particlesMat.color.setHex(0x10b981);
    } else {
      material.color.setHex(0x38bdf8);
      material.opacity = 0.16;
      coreMat.color.setHex(0x0ea5e9);
      particlesMat.color.setHex(0x38bdf8);
    }
  };

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  function animate() {
    requestAnimationFrame(animate);
    wireframeMesh.rotation.x += 0.0022;
    wireframeMesh.rotation.y += 0.0032;
    coreMesh.rotation.x -= 0.004;
    coreMesh.rotation.y -= 0.003;
    particleSystem.rotation.y += 0.0008;

    camera.position.x += (targetX * 6 - camera.position.x) * 0.04;
    camera.position.y += (-targetY * 6 - camera.position.y) * 0.04;
    camera.lookAt(scene.position);

    renderer.render(scene, camera);
  }
  animate();
})();