import {Composition, Still} from 'remotion';
import C from '../config.json';
import {Film} from './Film';
import {Thumbnail} from './Thumbnail';
export const Root = () => (<>
  <Composition id="Film" component={Film} durationInFrames={C.frames} fps={C.fps} width={C.width} height={C.height} />
  <Still id="Thumbnail" component={Thumbnail} width={C.width} height={C.height} />
</>);
