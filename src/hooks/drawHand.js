import { HandLandmarker } from '@mediapipe/tasks-vision'

export function drawHand(ctx, landmarks, width, height, reduceMotion) {
  const connections = HandLandmarker.HAND_CONNECTIONS

  ctx.lineWidth = reduceMotion ? 3 : 4
  ctx.strokeStyle = '#5eecc0'
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'

  for (const conn of connections) {
    const a = landmarks[conn.start]
    const b = landmarks[conn.end]
    if (!a || !b) continue
    ctx.beginPath()
    ctx.moveTo(a.x * width, a.y * height)
    ctx.lineTo(b.x * width, b.y * height)
    ctx.stroke()
  }

  for (const point of landmarks) {
    const x = point.x * width
    const y = point.y * height
    ctx.beginPath()
    ctx.arc(x, y, reduceMotion ? 4 : 5, 0, Math.PI * 2)
    ctx.fillStyle = '#f4f7fb'
    ctx.fill()
    ctx.lineWidth = 2
    ctx.strokeStyle = '#0f1216'
    ctx.stroke()
  }
}
