import engine.PlaneDefinition;
import engine.ProjectionImage;
import engine.Projector;
import engine.Volume;
import io.NrrdReader;
import io.PlaneCsvReader;
import io.PlaneEntry;
import io.ReadOptions;

import java.nio.file.Path;
import java.util.Arrays;
import java.util.zip.CRC32;

// Measures the Ex1 Java engine on our scan and planes. compare_engines.py --java runs it.
// Arguments: scan.nrrd planes.csv repeats
public final class JavaBenchmark {

    public static void main(String[] args) throws Exception {
        Volume volume = NrrdReader.read(Path.of(args[0]), ReadOptions.allowSigned());
        int repeats = Integer.parseInt(args[2]);
        for (PlaneEntry entry : PlaneCsvReader.read(Path.of(args[1]))) {
            PlaneDefinition plane = entry.plane();
            ProjectionImage image = new ProjectionImage(plane.width(), plane.height());
            for (int i = 0; i < repeats; i++) {         // warm-up, so Java can optimise the loop
                Projector.project(volume, plane, image);
            }
            double[] times = new double[repeats];
            for (int i = 0; i < repeats; i++) {
                long start = System.nanoTime();
                Projector.project(volume, plane, image);
                times[i] = (System.nanoTime() - start) / 1e6;
            }
            Arrays.sort(times);
            CRC32 pixels = new CRC32();                 // equal only if all the pixels are equal
            for (int y = 0; y < image.height(); y++) {
                for (int x = 0; x < image.width(); x++) {
                    pixels.update((int) image.get(x, y));
                }
            }
            System.out.println(plane.width() + " " + plane.height() + " " + times[repeats / 2] + " "
                    + times[repeats - 1] + " " + pixels.getValue());
        }
    }
}
