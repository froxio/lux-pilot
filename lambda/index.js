// C2C fulfillment for the autodimsensor virtual switch.
//
// Config lives in S3 and is served statically at harrislstud.io/autodimsensor/config.
// GH tile toggle → EXECUTE intent here → read config from S3, flip "enabled", write back → invalidate CF cache.
// Backend reads harrislstud.io/autodimsensor/config on each cycle — no separate write endpoint needed.
//
// AWS SDK v3 (@aws-sdk/client-s3, @aws-sdk/client-cloudfront) is bundled in the Node 20 Lambda runtime.
// Lambda execution role needs: s3:GetObject, s3:PutObject on BUCKET/CONFIG_KEY, cloudfront:CreateInvalidation.

import { S3Client, GetObjectCommand, PutObjectCommand } from "@aws-sdk/client-s3";
import { CloudFrontClient, CreateInvalidationCommand } from "@aws-sdk/client-cloudfront";

const s3 = new S3Client({});
const cf = new CloudFrontClient({});

const BUCKET = process.env.S3_BUCKET;
const CONFIG_KEY = process.env.S3_CONFIG_KEY ?? "autodimsensor/config";
const CF_DIST_ID = process.env.CF_DIST_ID;

const AGENT_USER_ID = "autodimsensor-user";
const DEVICE_ID = "autodimsensor-switch";

export const handler = async (event) => {
  let body;
  try {
    const raw = event.isBase64Encoded
      ? Buffer.from(event.body, "base64").toString("utf8")
      : event.body;
    body = JSON.parse(raw || "{}");
  } catch {
    return respond(400, { error: "invalid JSON" });
  }

  const { requestId } = body;
  const intent = body.inputs?.[0]?.intent;

  switch (intent) {
    case "action.devices.SYNC":
      return respond(200, handleSync(requestId));
    case "action.devices.QUERY":
      return respond(200, await handleQuery(requestId));
    case "action.devices.EXECUTE":
      return respond(200, await handleExecute(requestId, body.inputs[0].payload));
    default:
      return respond(400, { error: "unknown intent" });
  }
};

function handleSync(requestId) {
  return {
    requestId,
    payload: {
      agentUserId: AGENT_USER_ID,
      devices: [{
        id: DEVICE_ID,
        type: "action.devices.types.SWITCH",
        traits: ["action.devices.traits.OnOff"],
        name: { name: "Auto Dim Sensor" },
        willReportState: false,
        attributes: {},
      }],
    },
  };
}

async function handleQuery(requestId) {
  let on = true;
  try {
    const cfg = await readConfig();
    on = cfg.enabled !== false;
  } catch (err) {
    console.warn("Could not read config from S3, defaulting enabled=true:", err.message);
  }
  return {
    requestId,
    payload: { devices: { [DEVICE_ID]: { on, online: true } } },
  };
}

async function handleExecute(requestId, payload) {
  const on = payload.commands?.[0]?.execution?.[0]?.params?.on ?? true;
  let status = "SUCCESS";

  try {
    const cfg = await readConfig();
    cfg.enabled = on;
    await writeConfig(cfg);
  } catch (err) {
    console.error("Failed to update config in S3:", err.message);
    status = "ERROR";
  }

  return {
    requestId,
    payload: {
      commands: [{ ids: [DEVICE_ID], status, states: { on, online: true } }],
    },
  };
}

async function readConfig() {
  const resp = await s3.send(new GetObjectCommand({ Bucket: BUCKET, Key: CONFIG_KEY }));
  const body = await resp.Body.transformToString();
  return JSON.parse(body);
}

async function writeConfig(cfg) {
  await s3.send(new PutObjectCommand({
    Bucket: BUCKET,
    Key: CONFIG_KEY,
    Body: JSON.stringify(cfg),
    ContentType: "application/json",
  }));

  if (CF_DIST_ID) {
    await cf.send(new CreateInvalidationCommand({
      DistributionId: CF_DIST_ID,
      InvalidationBatch: {
        CallerReference: Date.now().toString(),
        Paths: { Quantity: 1, Items: [`/${CONFIG_KEY}`] },
      },
    }));
  }
}

const respond = (statusCode, body) => ({
  statusCode,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
