import io.github.bonigarcia.wdm.WebDriverManager;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;

// Evidence for test03 (added later, the original code is not touched): fixes the id typo
// in the browser only and prints what WTSPage.validarGif() would read.
public class GifProbe {
    public static void main(String[] args) {
        WebDriverManager.chromedriver().setup();
        WebDriver d = new ChromeDriver(new ChromeOptions().setHeadless(true));
        try {
            d.get("http://tomcat.example.com:8081/rps/");
            ((JavascriptExecutor) d).executeScript("document.getElementById('conrgrats').id = 'congrats'");
            WebElement div = d.findElement(By.id("congrats"));
            String bg = div.getCssValue("background-image");
            System.out.println("GIF_PROBE=With the id fixed in the browser, getCssValue(\"url\") returns \""
                    + div.getCssValue("url") + "\" and getCssValue(\"background-image\") starts with "
                    + bg.substring(0, Math.min(36, bg.length())) + "...");
        } finally {
            d.quit();
        }
    }
}
