import React from "react";
import { Composition } from "remotion";
import { AvatarVideo } from "./AvatarVideo";
import scenesJson from "./data/scenes.json";

const LandscapeComp: React.FC = () => <AvatarVideo orientation="landscape" />;
const PortraitComp: React.FC = () => <AvatarVideo orientation="portrait" />;

export const RemotionRoot: React.FC = () => {
  const fps = scenesJson.fps;
  const durationInFrames = scenesJson.durationInFrames;

  return (
    <>
      <Composition
        id="AvatarMotion16x9"
        component={LandscapeComp}
        durationInFrames={durationInFrames}
        fps={fps}
        width={1920}
        height={1080}
      />
      <Composition
        id="AvatarMotion9x16"
        component={PortraitComp}
        durationInFrames={durationInFrames}
        fps={fps}
        width={1080}
        height={1920}
      />
    </>
  );
};
